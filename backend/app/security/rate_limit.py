"""S14 shared cross-worker API rate limiting with trusted-proxy IP parsing."""

from __future__ import annotations

import ipaddress
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Literal, Protocol

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from app.auth.tokens import InvalidToken, read_token
from app.config import Settings, settings
from app.db import SessionLocal
from app.models.rate_limit import RateLimitBucket
from app.request_id import REQUEST_ID_HEADER, get_request_id

RouteGroup = Literal["otp", "events", "general"]
IpNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

_OTP_PATHS = frozenset({"/auth/otp/request", "/auth/otp/verify"})
_EVENTS_PATH = "/events/batch"
_EXEMPT_PATHS = frozenset({"/health"})
_PRUNE_INTERVAL = 100


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int
    group: RouteGroup


class RateLimitStore(Protocol):
    def hit(
        self, bucket_key: str, *, limit: int, window_seconds: int, now_ts: float
    ) -> tuple[int, int]:
        """Increment bucket for the active window and return ``(count, retry_after_seconds)``."""
        ...


class PostgresRateLimitStore:
    """Atomic PostgreSQL-backed counter store shared across all API worker processes."""

    def __init__(self, session_factory: sessionmaker[Session] = SessionLocal) -> None:
        self._session_factory = session_factory
        self._prune_lock = Lock()
        self._hits_since_prune = 0

    def hit(
        self,
        bucket_key: str,
        *,
        limit: int,
        window_seconds: int,
        now_ts: float,
    ) -> tuple[int, int]:
        del limit  # limit is enforced by the caller; store tracks exact hit counts.
        window_start = int(now_ts // window_seconds) * window_seconds
        window_end = window_start + window_seconds
        retry_after = max(1, math.ceil(window_end - now_ts))
        expires_at = datetime.fromtimestamp(window_end, tz=UTC) + timedelta(seconds=window_seconds)

        with self._session_factory() as db:
            stmt = (
                pg_insert(RateLimitBucket)
                .values(
                    bucket_key=bucket_key,
                    window_start=window_start,
                    request_count=1,
                    expires_at=expires_at,
                )
                .on_conflict_do_update(
                    index_elements=[RateLimitBucket.bucket_key, RateLimitBucket.window_start],
                    set_={"request_count": RateLimitBucket.request_count + 1},
                )
                .returning(RateLimitBucket.request_count)
            )
            count = int(db.execute(stmt).scalar_one())

            with self._prune_lock:
                self._hits_since_prune += 1
                prune = self._hits_since_prune >= _PRUNE_INTERVAL
                if prune:
                    self._hits_since_prune = 0
            if prune:
                cutoff = datetime.fromtimestamp(now_ts, tz=UTC)
                db.execute(delete(RateLimitBucket).where(RateLimitBucket.expires_at < cutoff))

            db.commit()
        return count, retry_after


def clear_rate_limit_buckets(session_factory: sessionmaker[Session] = SessionLocal) -> None:
    """Delete all active rate-limit counters (intended for isolated test cleanup)."""
    with session_factory() as db:
        db.execute(delete(RateLimitBucket))
        db.commit()


def parse_trusted_proxies(raw_entries: list[str]) -> tuple[IpNetwork, ...]:
    networks: list[IpNetwork] = []
    for entry in raw_entries:
        try:
            networks.append(ipaddress.ip_network(entry, strict=False))
        except ValueError:
            continue
    return tuple(networks)


def _is_trusted_ip(raw_ip: str, trusted_proxies: tuple[IpNetwork, ...]) -> bool:
    if not trusted_proxies:
        return False
    try:
        addr = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False
    return any(addr in network for network in trusted_proxies)


def _valid_ip(raw_ip: str) -> str | None:
    cleaned = raw_ip.strip()
    try:
        return str(ipaddress.ip_address(cleaned))
    except ValueError:
        return None


def resolve_client_ip(request: Request, trusted_proxies: tuple[IpNetwork, ...]) -> str:
    """Extract client IP, trusting proxy headers ONLY when the direct peer is configured."""
    peer_host = request.client.host if request.client is not None and request.client.host else ""
    if not peer_host:
        return "unknown"

    if not _is_trusted_ip(peer_host, trusted_proxies):
        # Untrusted direct peer (or no proxies configured): ignore X-Forwarded-For / X-Real-IP.
        return peer_host

    xff = request.headers.get("x-forwarded-for")
    if xff:
        # Walk right-to-left skipping configured proxies so spoofed leftmost entries cannot win.
        parsed_hops = [ip for part in xff.split(",") if (ip := _valid_ip(part)) is not None]
        for hop in reversed(parsed_hops):
            if not _is_trusted_ip(hop, trusted_proxies):
                return hop
        if parsed_hops:
            return parsed_hops[0]

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        parsed_real = _valid_ip(real_ip)
        if parsed_real is not None:
            return parsed_real

    return peer_host


def _extract_verified_user_id(request: Request, cfg: Settings) -> str | None:
    auth_header = request.headers.get("authorization")
    if not auth_header:
        return None
    scheme, _, token = auth_header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    try:
        user_id = read_token(token.strip(), cfg=cfg)
    except InvalidToken:
        return None
    return str(user_id)


def classify_route(path: str) -> RouteGroup:
    if path in _OTP_PATHS:
        return "otp"
    if path == _EVENTS_PATH:
        return "events"
    return "general"


def evaluate_request_limit(
    request: Request,
    *,
    cfg: Settings,
    trusted_proxies: tuple[IpNetwork, ...],
    store: RateLimitStore,
    now_ts: float,
) -> RateLimitDecision | None:
    """Evaluate route budget for an incoming request, or return None if exempt."""
    if not cfg.rate_limit_enabled:
        return None
    if request.method.upper() == "OPTIONS" or request.url.path in _EXEMPT_PATHS:
        return None

    group = classify_route(request.url.path)
    client_ip = resolve_client_ip(request, trusted_proxies)

    if group == "otp":
        bucket_key = f"otp:ip:{client_ip}"
        limit = cfg.rate_limit_otp_per_window
    elif group == "events":
        user_id = _extract_verified_user_id(request, cfg)
        actor = f"user:{user_id}" if user_id is not None else f"ip:{client_ip}"
        bucket_key = f"events:{actor}"
        limit = cfg.rate_limit_events_per_window
    else:
        user_id = _extract_verified_user_id(request, cfg)
        if user_id is not None:
            bucket_key = f"general:user:{user_id}"
            limit = cfg.rate_limit_general_per_window
        else:
            bucket_key = f"general:ip:{client_ip}"
            limit = cfg.rate_limit_general_anon_per_window

    count, retry_after = store.hit(
        bucket_key,
        limit=limit,
        window_seconds=cfg.rate_limit_window_seconds,
        now_ts=now_ts,
    )
    allowed = count <= limit
    remaining = max(0, limit - count)
    return RateLimitDecision(
        allowed=allowed,
        limit=limit,
        remaining=remaining,
        retry_after_seconds=retry_after,
        group=group,
    )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Shared cross-worker rate-limiting middleware returning 429 with Retry-After."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        cfg: Settings | None = None,
        store: RateLimitStore | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(app)
        self._cfg = cfg
        self._store: RateLimitStore = store or PostgresRateLimitStore()
        self._clock = clock

    def _active_settings(self) -> Settings:
        return self._cfg if self._cfg is not None else settings

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        cfg = self._active_settings()
        trusted_proxies = parse_trusted_proxies(cfg.parsed_trusted_proxies)
        decision = await run_in_threadpool(
            evaluate_request_limit,
            request,
            cfg=cfg,
            trusted_proxies=trusted_proxies,
            store=self._store,
            now_ts=self._clock(),
        )
        if decision is None:
            return await call_next(request)

        if not decision.allowed:
            request_id = get_request_id(request)
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again shortly."},
                headers={
                    "Retry-After": str(decision.retry_after_seconds),
                    "X-RateLimit-Limit": str(decision.limit),
                    "X-RateLimit-Remaining": "0",
                    REQUEST_ID_HEADER: request_id,
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(decision.limit)
        response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
        return response
