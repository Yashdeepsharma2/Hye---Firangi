"""Firangi API foundation and MongoDB application lifecycle."""

from contextlib import asynccontextmanager
import asyncio
import time

from fastapi import FastAPI

from app.config import Settings, get_settings
from app.core.errors import SafeErrorMiddleware, register_error_handlers
from app.core.maintenance import MaintenancePolicyMiddleware
from app.core.request_bounds import RequestBoundsMiddleware, document_request_bounds
from app.core.active_session import ActiveSessionGuard
from app.core.owner_session import OwnerSessionGuard
from app.core.rate_limiter import RateLimiter
from app.db.mongo import MongoDatabase
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.routes.owner_admin import router as owner_router
from app.routes.security_gate import router as integrity_router
from app.routes.agent_brain import router as agent_router
from app.routes.math_tools import router as math_router
from app.routes.plans import router as plans_router
from app.services.plan_catalog import PlanCatalog
from app.services.signup import SignupService
from app.services.signup_verification import SignupVerificationService
from app.services.signup_resend import SignupResendService
from app.services.login import LoginService
from app.services.session_transfer import SessionTransferService
from app.services.logout import LogoutService
from app.services.owner_logout import OwnerLogoutService
from app.services.user_profile import UserProfileService
from app.services.password_reset import PasswordResetService
from app.services.owner_login import OwnerLoginService
from app.services.session_cleanup import SessionCleanup
from app.services.integrity_check import IntegrityCheckService
from app.services.brevo_smtp import queue_from_settings


async def _close_services(*services) -> None:
    """Attempt every shutdown in order, even if an earlier service fails.

    Cancellation is re-raised after remaining cleanup attempts. An individual
    service can still hang or a repeated cancellation can interrupt cleanup;
    this is not a durable-delivery or process-crash guarantee.
    """
    failed = False
    cancelled = False
    for service in services:
        if service is None:
            continue
        try:
            await service.close()
        except asyncio.CancelledError:
            cancelled = True
        except Exception:
            failed = True
    if cancelled:
        raise asyncio.CancelledError()
    if failed:
        raise RuntimeError("Application cleanup failed") from None


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    development = settings.app_env == "development"

    @asynccontextmanager
    async def lifespan(api: FastAPI):
        mongo = MongoDatabase(settings.mongo_uri.get_secret_value())
        mail_queue = None
        signup_service = None
        login_service = None
        password_reset = None
        owner_login = None
        cleanup = None
        try:
            await mongo.connect()
            api.state.mongo = mongo
            signing_secret = settings.app_signing_secret.get_secret_value()
            api.state.rate_limiter = RateLimiter(mongo.db, secret=signing_secret) if signing_secret.strip() else None
            api.state.active_session_guard = (ActiveSessionGuard(mongo.db, secret=settings.app_signing_secret)
                                              if signing_secret.strip() else None)
            api.state.owner_session_guard = (OwnerSessionGuard(mongo.db, secret=settings.app_signing_secret)
                                             if signing_secret.strip() else None)
            cleanup = SessionCleanup(mongo.db)
            cleanup.start()
            api.state.session_cleanup = cleanup
            api.state.logout_service = LogoutService(mongo.db)
            api.state.owner_logout_service = OwnerLogoutService(mongo.db)
            api.state.user_profile_service = UserProfileService(mongo.db)
            api.state.plan_catalog = PlanCatalog(mongo.db)
            mail_queue = queue_from_settings(settings, db=mongo.db)
            if mail_queue is not None:
                mail_queue.start()
            api.state.mail_queue = mail_queue
            api.state.integrity_service = (IntegrityCheckService(mongo.db, mail_queue, secret=settings.app_signing_secret,
                                            package=settings.expected_pkg_name, cert=settings.expected_cert_sha256)
                                           if signing_secret.strip() else None)
            if mail_queue is not None and signing_secret.strip():
                signup_service = SignupService(mongo.db, mail_queue, secret=settings.app_signing_secret)
            api.state.signup_resend = (SignupResendService(mongo.db, mail_queue, secret=settings.app_signing_secret)
                                       if mail_queue is not None and signing_secret.strip() else None)
            login_service = LoginService(mongo.db, secret=settings.app_signing_secret) if signing_secret.strip() else None
            api.state.login_service = login_service
            password_reset = PasswordResetService(mongo.db, mail_queue, secret=settings.app_signing_secret) if signing_secret.strip() else None
            api.state.password_reset = password_reset
            owner_login = OwnerLoginService(mongo.db, mail_queue, secret=settings.app_signing_secret) if signing_secret.strip() else None
            api.state.owner_login = owner_login
            api.state.session_transfer = (SessionTransferService(mongo.db, mail_queue, secret=settings.app_signing_secret)
                                          if signing_secret.strip() else None)
            api.state.signup_service = signup_service
            api.state.signup_verification = (SignupVerificationService(mongo.db, mail_queue, secret=settings.app_signing_secret)
                                             if signing_secret.strip() else None)
            api.state.started_at = time.monotonic()
            yield
        finally:
            api.state.started_at = None
            api.state.rate_limiter = None
            api.state.active_session_guard = None
            api.state.owner_session_guard = None
            api.state.session_cleanup = None
            api.state.logout_service = None
            api.state.owner_logout_service = None
            api.state.user_profile_service = None
            api.state.plan_catalog = None
            api.state.mail_queue = None
            api.state.integrity_service = None
            api.state.login_service = None
            api.state.password_reset = None
            api.state.owner_login = None
            api.state.session_transfer = None
            api.state.signup_service = None
            api.state.signup_resend = None
            api.state.signup_verification = None
            try:
                await _close_services(cleanup, owner_login, password_reset, login_service, signup_service, mail_queue)
            finally:
                api.state.mongo = None
                mongo.close()

    api = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Firangi API foundation; active-session guard is available for user routes.",
        docs_url="/docs" if development else None,
        redoc_url="/redoc" if development else None,
        openapi_url="/openapi.json" if development else None,
        debug=False,
        lifespan=lifespan,
    )

    # Last-added is outermost: safe errors/no-store wrap maintenance and bounds.
    # Development remains unchanged; production must enforce maintenance.
    api.add_middleware(RequestBoundsMiddleware)
    api.add_middleware(MaintenancePolicyMiddleware, enabled=not development)
    api.add_middleware(SafeErrorMiddleware)
    register_error_handlers(api)
    api.include_router(health_router)
    api.include_router(auth_router)
    api.include_router(owner_router)
    api.include_router(integrity_router)
    api.include_router(agent_router)
    api.include_router(math_router)
    api.include_router(plans_router)
    api.state.plan_catalog_enabled = settings.plan_catalog_enabled
    document_request_bounds(api)

    @api.get("/", tags=["foundation"])
    async def root() -> dict[str, str]:
        return {"app": settings.app_name, "status": "foundation"}

    return api


app = create_app()
