"""Signup initiation, verification and signup OTP resend."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.rate_limiter import enforce_rate_limit
from app.core.active_session import ActiveSession, SessionRevoked, require_active_session
from app.core.security import InvalidAccessToken
from app.models.auth import SignupAccepted, SignupRequest, SignupVerificationRequest, SignupVerificationResponse, SignupResendRequest, LoginRequest, TransferStartRequest, TransferConfirmRequest
from app.services.signup import SignupUnavailable
from app.services.signup_verification import SignupVerificationService, VerificationUnavailable
from app.services.signup_resend import ResendUnavailable
from app.services.login import InvalidCredentials, LoginUnavailable, SessionAlreadyActive
from app.services.session_transfer import TransferUnavailable
from app.services.logout import LogoutUnavailable
from app.services.password_reset import ResetUnavailable
from app.models.auth import (PasswordResetRequest, PasswordResetConfirmRequest, OwnerLoginRequest,
                             OwnerLoginConfirmRequest, OwnerTokenResponse)
from app.services.owner_login import InvalidOwnerCredentials, OwnerLoginUnavailable
from app.services.user_profile import ProfileUnavailable

router = APIRouter(prefix="/auth", tags=["auth"])


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(repr=False)
    email: str = Field(repr=False)
    language_pref: str


@router.get("/profile", response_model=UserProfileResponse,
            responses={401: {"description": "Invalid or revoked user session"},
                       429: {"description": "Rate limited"}, 503: {"description": "Profile unavailable"}})
async def profile(request: Request, session: ActiveSession = Depends(require_active_session)) -> UserProfileResponse:
    """Current user's minimal read-only account details; never an owner/admin route."""
    await enforce_rate_limit(request, "profile", email=session.email)
    service = getattr(request.app.state, "user_profile_service", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        data = await service.read(session)
    except SessionRevoked:
        raise HTTPException(status_code=401, detail={"code": "SESSION_REVOKED"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except InvalidAccessToken:
        raise HTTPException(status_code=401, detail={"code": "INVALID_ACCESS_TOKEN"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except ProfileUnavailable:
        raise HTTPException(status_code=503) from None
    return UserProfileResponse(**data)


@router.post("/signup", response_model=SignupAccepted, status_code=status.HTTP_202_ACCEPTED)
async def signup(data: SignupRequest, request: Request) -> SignupAccepted:
    await enforce_rate_limit(request, "otp_send", email=data.email)
    service = getattr(request.app.state, "signup_service", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        await service.signup(data)
    except SignupUnavailable:
        raise HTTPException(status_code=503) from None
    return SignupAccepted()


@router.post("/signup/verify", response_model=SignupVerificationResponse)
async def verify_signup(data: SignupVerificationRequest, request: Request, response: Response) -> SignupVerificationResponse:
    await enforce_rate_limit(request, "otp_verify", email=data.email)
    service: SignupVerificationService | None = getattr(request.app.state, "signup_verification", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        token = await service.verify(email=data.email, otp=data.otp, phone_label=data.phone_label)
    except VerificationUnavailable:
        raise HTTPException(status_code=503) from None
    if token is None:
        raise HTTPException(status_code=400, detail={"code": "INVALID_SIGNUP_OTP"})
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return SignupVerificationResponse(access_token=token)


@router.post("/signup/resend", response_model=SignupAccepted, status_code=status.HTTP_202_ACCEPTED)
async def resend_signup(data: SignupResendRequest, request: Request) -> SignupAccepted:
    await enforce_rate_limit(request, "otp_send", email=data.email)
    service = getattr(request.app.state, "signup_resend", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        await service.resend(email=data.email)
    except ResendUnavailable:
        raise HTTPException(status_code=503) from None
    return SignupAccepted()


@router.post("/login", response_model=SignupVerificationResponse,
             responses={401: {"description": "Invalid credentials"},
                        409: {"description": "An active session already exists"},
                        429: {"description": "Rate limited"},
                        503: {"description": "Login unavailable"}})
async def login(data: LoginRequest, request: Request, response: Response):
    await enforce_rate_limit(request, "login", email=data.email)
    service = getattr(request.app.state, "login_service", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        token = await service.login(email=data.email, password=data.password.get_secret_value(),
                                    phone_label=data.phone_label)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS"}) from None
    except LoginUnavailable:
        raise HTTPException(status_code=503) from None
    except SessionAlreadyActive as exc:
        return JSONResponse(status_code=409, headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
                            content={"error": {"code": "SESSION_ALREADY_ACTIVE",
                                               "message": "An active session already exists.",
                                               "request_id": request.state.request_id},
                                     "session": {"phone_label": exc.phone_label,
                                                 "started_at_utc_hour": exc.started_at_utc_hour}})
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return SignupVerificationResponse(access_token=token)


async def _transfer_authenticate(request: Request, email: str, password: str):
    await enforce_rate_limit(request, "login", email=email)
    service = getattr(request.app.state, "login_service", None)
    if service is None or getattr(request.app.state, "session_transfer", None) is None:
        raise HTTPException(status_code=503)
    try:
        return await service.authenticate(email=email, password=password)
    except InvalidCredentials:
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS"}) from None
    except LoginUnavailable:
        raise HTTPException(status_code=503) from None


@router.post("/session/transfer/request", response_model=SignupAccepted, status_code=status.HTTP_202_ACCEPTED)
async def request_transfer(data: TransferStartRequest, request: Request) -> SignupAccepted:
    user = await _transfer_authenticate(request, data.email, data.password.get_secret_value())
    await enforce_rate_limit(request, "otp_send", email=data.email)
    try:
        await request.app.state.session_transfer.start(user)
    except TransferUnavailable:
        raise HTTPException(status_code=503) from None
    return SignupAccepted()


@router.post("/session/transfer/confirm", response_model=SignupVerificationResponse)
async def confirm_transfer(data: TransferConfirmRequest, request: Request, response: Response) -> SignupVerificationResponse:
    user = await _transfer_authenticate(request, data.email, data.password.get_secret_value())
    await enforce_rate_limit(request, "otp_verify", email=data.email)
    try:
        token = await request.app.state.session_transfer.confirm(user, otp=data.otp, phone_label=data.phone_label)
    except TransferUnavailable:
        raise HTTPException(status_code=503) from None
    if token is None:
        raise HTTPException(status_code=400, detail={"code": "INVALID_TRANSFER_OTP"})
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return SignupVerificationResponse(access_token=token)


@router.get("/session", responses={401: {"description": "Invalid or revoked session"},
                                  503: {"description": "Session check unavailable"}})
async def session_status(response: Response, session: ActiveSession = Depends(require_active_session)) -> dict[str, bool]:
    # Deliberately expose no account data or session identifiers.
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return {"active": True}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response,
             responses={401: {"description": "Invalid or revoked session"},
                        503: {"description": "Logout unavailable"}})
async def logout(request: Request, session: ActiveSession = Depends(require_active_session)) -> Response:
    service = getattr(request.app.state, "logout_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={"code": "LOGOUT_UNAVAILABLE"})
    try:
        await service.logout(session)
    except SessionRevoked:
        raise HTTPException(status_code=401, detail={"code": "SESSION_REVOKED"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except InvalidAccessToken:
        raise HTTPException(status_code=401, detail={"code": "INVALID_ACCESS_TOKEN"},
                            headers={"WWW-Authenticate": "Bearer"}) from None
    except LogoutUnavailable:
        raise HTTPException(status_code=503, detail={"code": "LOGOUT_UNAVAILABLE"}) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT,
                    headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


@router.post("/password/reset/request", response_model=SignupAccepted, status_code=status.HTTP_202_ACCEPTED)
async def request_password_reset(data: PasswordResetRequest, request: Request) -> SignupAccepted:
    await enforce_rate_limit(request, "otp_send", email=data.email)
    service = getattr(request.app.state, "password_reset", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        await service.request(email=data.email)
    except ResetUnavailable:
        raise HTTPException(status_code=503) from None
    return SignupAccepted()


@router.post("/password/reset/confirm", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def confirm_password_reset(data: PasswordResetConfirmRequest, request: Request) -> Response:
    await enforce_rate_limit(request, "otp_verify", email=data.email)
    service = getattr(request.app.state, "password_reset", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        success = await service.confirm(email=data.email, otp=data.otp, new_password=data.new_password.get_secret_value())
    except ResetUnavailable:
        raise HTTPException(status_code=503) from None
    if not success:
        raise HTTPException(status_code=400, detail={"code": "INVALID_RESET_OTP"})
    return Response(status_code=204, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


async def _owner_authenticate(request: Request, email: str, password: str):
    await enforce_rate_limit(request, "owner_login", email=email)
    service = getattr(request.app.state, "owner_login", None)
    if service is None:
        raise HTTPException(status_code=503)
    try:
        return await service.authenticate(email, password)
    except InvalidOwnerCredentials:
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS"}) from None
    except OwnerLoginUnavailable:
        raise HTTPException(status_code=503) from None


@router.post("/owner/login", response_model=OwnerTokenResponse,
             responses={202: {"description": "Email verification required"}})
async def owner_login(data: OwnerLoginRequest, request: Request):
    owner = await _owner_authenticate(request, data.email, data.password.get_secret_value())
    if owner.email_2fa_enabled:
        await enforce_rate_limit(request, "otp_send", email=data.email)
    try:
        token = await request.app.state.owner_login.login(owner)
    except OwnerLoginUnavailable:
        raise HTTPException(status_code=503) from None
    headers = {"Cache-Control": "no-store", "Pragma": "no-cache"}
    if token is None:
        return JSONResponse(status_code=202, content={"verification_required": True}, headers=headers)
    return JSONResponse(content=OwnerTokenResponse(access_token=token).model_dump(), headers=headers)


@router.post("/owner/login/confirm", response_model=OwnerTokenResponse)
async def owner_login_confirm(data: OwnerLoginConfirmRequest, request: Request, response: Response):
    owner = await _owner_authenticate(request, data.email, data.password.get_secret_value())
    await enforce_rate_limit(request, "otp_verify", email=data.email)
    try:
        token = await request.app.state.owner_login.confirm(owner, data.otp)
    except OwnerLoginUnavailable:
        raise HTTPException(status_code=503) from None
    if token is None:
        raise HTTPException(status_code=400, detail={"code": "INVALID_OWNER_OTP"})
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return OwnerTokenResponse(access_token=token)
