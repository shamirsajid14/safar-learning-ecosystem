import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    activity_runs,
    admin,
    admin_audit,
    assignments,
    auth,
    care_team,
    catalog,
    children,
    classes,
    content_review,
    events,
    health,
    history,
    me,
    media,
    notices,
    onboarding,
    plans,
    practice_review,
    privacy,
    profile,
    reviews,
    scoring,
    sessions,
    speech,
    support_signals,
    teacher_extensions,
    therapist_extensions,
    today,
    tutor,
)
from app.config import Settings, settings
from app.request_id import REQUEST_ID_HEADER, RequestIdMiddleware
from app.security.rate_limit import RateLimitMiddleware, RateLimitStore
from app.security.startup import validate_startup_settings
from app.storage import ensure_bucket_exists


def create_app(
    app_settings: Settings | None = None,
    *,
    rate_limit_store: RateLimitStore | None = None,
    clock: Callable[[], float] = time.time,
) -> FastAPI:
    """Build the FastAPI application with S13-S16 production security controls."""
    cfg = app_settings if app_settings is not None else settings

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        validate_startup_settings(app_settings)
        ensure_bucket_exists()
        yield

    # S16: Disable public Swagger UI, ReDoc and OpenAPI schema outside development.
    application = FastAPI(
        title="Learning Ecosystem API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if cfg.is_development else None,
        redoc_url="/redoc" if cfg.is_development else None,
        openapi_url="/openapi.json" if cfg.is_development else None,
    )

    # Middleware runs LIFO on request entry: CORS -> RequestId -> RateLimit -> Router.
    # Auth is a bearer header, never a cookie, so credentials stay off.
    application.add_middleware(
        RateLimitMiddleware,
        cfg=app_settings,
        store=rate_limit_store,
        clock=clock,
    )
    application.add_middleware(RequestIdMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.parsed_cors_origins,
        allow_origin_regex=(
            r"^http://(localhost|127\.0\.0\.1)(:\d+)?$" if cfg.is_development else None
        ),
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", REQUEST_ID_HEADER],
        expose_headers=[
            REQUEST_ID_HEADER,
            "Retry-After",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
        ],
        allow_credentials=False,
        max_age=600,
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(admin.router)
    application.include_router(assignments.router)
    application.include_router(catalog.router)
    application.include_router(care_team.router)
    application.include_router(events.router)
    application.include_router(profile.router)
    application.include_router(plans.router)
    application.include_router(practice_review.router)
    application.include_router(privacy.router)
    application.include_router(scoring.router)
    application.include_router(onboarding.router)
    application.include_router(children.router)
    application.include_router(classes.router)
    application.include_router(history.router)
    application.include_router(me.router)
    application.include_router(sessions.router)
    application.include_router(activity_runs.router)
    application.include_router(today.router)
    application.include_router(media.router)
    application.include_router(speech.router)
    application.include_router(support_signals.router)
    application.include_router(tutor.router)
    application.include_router(notices.router)
    application.include_router(reviews.router)
    application.include_router(admin_audit.router)
    application.include_router(content_review.router)
    application.include_router(teacher_extensions.router)
    application.include_router(therapist_extensions.router)
    return application


app = create_app()
