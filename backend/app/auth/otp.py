"""Phone one-time codes. Codes are 6 digits, live `otp_ttl_minutes`, allow
`otp_max_attempts` guesses, and only their HMAC is stored."""

import hashlib
import hmac
import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import OtpCode

logger = logging.getLogger(__name__)


class OtpError(Exception):
    pass


class TooManyRequests(OtpError):
    pass


class SmsSender(Protocol):
    def send(self, phone: str, text: str) -> None: ...


class LogSmsSender:
    """Development only: writes the code to the server log instead of sending an SMS."""

    def send(self, phone: str, text: str) -> None:
        logger.warning("DEV SMS to %s: %s", phone, text)


def get_sms_sender() -> SmsSender:
    if settings.sms_provider == "log" and settings.is_development:
        return LogSmsSender()
    raise OtpError(f"no SMS provider configured for env={settings.env}")


def _hash(phone: str, code: str) -> str:
    return hmac.new(
        settings.jwt_secret.encode(), f"{phone}:{code}".encode(), hashlib.sha256
    ).hexdigest()


def request_code(db: Session, phone: str, sender: SmsSender) -> str:
    """Create and send a code. Returns the code (only ever shown to callers in dev)."""
    now = datetime.now(UTC)
    recent = db.scalar(
        select(func.count())
        .select_from(OtpCode)
        .where(OtpCode.phone == phone, OtpCode.created_at > now - timedelta(minutes=10))
    )
    if (recent or 0) >= settings.otp_max_requests:
        raise TooManyRequests("too many codes requested; try again in a few minutes")

    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        OtpCode(
            phone=phone,
            code_hash=_hash(phone, code),
            expires_at=now + timedelta(minutes=settings.otp_ttl_minutes),
        )
    )
    db.flush()
    sender.send(phone, f"Your Safar code is {code}")
    return code


def lock_phone(db: Session, phone: str) -> None:
    """Serialize requests, verification and administrative resets for one phone."""
    db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(phone, 0))))


def _locked(db: Session, phone: str, now: datetime) -> bool:
    # Count failures across all codes since the last reset. Success also increments attempts.
    # Keep failures for 24h after code expiry so a late guess never ages out early.
    failures = db.scalar(
        select(
            func.sum(
                case(
                    (OtpCode.used_at.is_not(None) & (OtpCode.attempts > 0), OtpCode.attempts - 1),
                    else_=OtpCode.attempts,
                )
            )
        ).where(
            OtpCode.phone == phone,
            OtpCode.reset_at.is_(None),
            OtpCode.expires_at > now - timedelta(days=1),
        )
    )
    return (failures or 0) >= settings.otp_daily_max_failures


def reset_lockout(db: Session, phone: str) -> bool:
    """Caller holds lock_phone. Preserve attempts and the independent SMS request limit."""
    now = datetime.now(UTC)
    if not _locked(db, phone, now):
        return False
    db.execute(
        update(OtpCode)
        .where(
            OtpCode.phone == phone,
            OtpCode.reset_at.is_(None),
            OtpCode.expires_at > now - timedelta(days=1),
        )
        .values(reset_at=now)
    )
    return True


def verify_code(db: Session, phone: str, code: str) -> None:
    """Consume a valid code for this phone, or raise OtpError."""
    now = datetime.now(UTC)
    if _locked(db, phone, now):
        raise OtpError("login temporarily locked; try again later")

    otp = db.scalar(
        select(OtpCode)
        .where(
            OtpCode.phone == phone,
            OtpCode.used_at.is_(None),
            OtpCode.reset_at.is_(None),
            OtpCode.expires_at > now,
        )
        .order_by(OtpCode.created_at.desc())
        .with_for_update()
    )
    if otp is None or otp.attempts >= settings.otp_max_attempts:
        raise OtpError("code expired or not requested")
    otp.attempts += 1
    if not hmac.compare_digest(otp.code_hash, _hash(phone, code)):
        db.flush()
        raise OtpError("wrong code")
    otp.used_at = now
    db.flush()
