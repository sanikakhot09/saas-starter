from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.dependencies import bearer_scheme, current_session_id, get_current_user, require_role
from app.core.providers.email_factory import get_email_sender
from app.core.rate_limit import auth_rate_limiter
from app.core.responses import success
from app.db.session import get_db
from app.modules.auth.schemas import (
    ForgotPasswordRequest, LoginRequest, RegisterRequest, ResetPasswordRequest, VerifyEmailRequest,
)
from app.modules.auth.services import AuthService
from app.modules.users.schemas import UserCreate
from app.modules.users.models import User
from app.modules.users.services import UserService

router = APIRouter(prefix="/auth", tags=["auth"])
REFRESH_COOKIE = "saas_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth/refresh"
admin_access = require_role("ADMIN", "SUPER_ADMIN")


def _service(session: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(session, get_email_sender())


def _registration_service(session: AsyncSession = Depends(get_db)) -> AuthService:
    settings = get_settings()
    email_sender = get_email_sender() if settings.smtp_host or settings.environment == "development" else None
    return AuthService(session, email_sender)


def _password_service(session: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(session)


async def _optional_actor(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    return await get_current_user(credentials, session)


def _user_data(user: User) -> dict:
    return {
        "id": str(user.id), "username": user.username, "full_name": user.full_name, "email": user.email,
        "role": user.role, "avatar_url": user.avatar_url,
    }


def _managed_user_data(user: User) -> dict:
    return {
        **_user_data(user),
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat(),
    }


def _refresh_cookie_name(tab_id: UUID | None) -> str:
    return f"{REFRESH_COOKIE}_{tab_id.hex}" if tab_id else REFRESH_COOKIE


def _refresh_cookie_path(tab_id: UUID | None) -> str:
    return f"{REFRESH_COOKIE_PATH}/{tab_id}" if tab_id else "/"


def _set_refresh_cookie(response: Response, token: str, tab_id: UUID | None) -> None:
    response.set_cookie(
        _refresh_cookie_name(tab_id), token, httponly=True, secure=get_settings().secure_cookies,
        samesite="lax", path=_refresh_cookie_path(tab_id),
        max_age=get_settings().refresh_token_days * 86400,
    )


def _delete_refresh_cookie(response: Response, tab_id: UUID | None) -> None:
    response.delete_cookie(
        _refresh_cookie_name(tab_id), path=_refresh_cookie_path(tab_id), samesite="lax",
    )


@router.post(
    "/register", status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limiter.dependency(5, 3600))],
)
async def register(payload: RegisterRequest, service: AuthService = Depends(_registration_service)):
    user, verification_required = await service.register(
        full_name=payload.full_name, email=str(payload.email), password=payload.password,
    )
    return success(
        {"user": _user_data(user), "verification_required": verification_required},
        "Verification link sent to your registered email. Please check your inbox."
        if verification_required
        else "Account registered successfully",
    )


@router.post("/login", dependencies=[Depends(auth_rate_limiter.dependency(10, 60))])
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    tab_id: UUID | None = Header(default=None, alias="X-Auth-Tab-Id"),
    service: AuthService = Depends(_service),
):
    user, access_token, refresh_token, _ = await service.login(
        email=str(payload.email), password=payload.password,
        user_agent=request.headers.get("user-agent", ""),
        ip_address=request.client.host if request.client else "",
    )
    _set_refresh_cookie(response, refresh_token, tab_id)
    return success({"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer", "user": _user_data(user)}, "Signed in")


async def _refresh_session(
    request: Request,
    response: Response,
    service: AuthService,
    tab_id: UUID | None,
):
    token = request.cookies.get(_refresh_cookie_name(tab_id))
    legacy_cookie_migrated = False
    if not token and tab_id is not None:
        token = request.cookies.get(REFRESH_COOKIE)
        legacy_cookie_migrated = token is not None
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token is missing")
    user, access_token, refresh_token, _ = await service.refresh(token)
    _set_refresh_cookie(response, refresh_token, tab_id)
    if legacy_cookie_migrated:
        response.delete_cookie(REFRESH_COOKIE, path="/", samesite="lax")
    return success({"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer", "user": _user_data(user)}, "Session refreshed")


@router.post("/refresh/{tab_id}", dependencies=[Depends(auth_rate_limiter.dependency(60, 60))])
async def refresh_tab_session(
    tab_id: UUID,
    request: Request,
    response: Response,
    service: AuthService = Depends(_service),
):
    return await _refresh_session(request, response, service, tab_id)


@router.post("/refresh", dependencies=[Depends(auth_rate_limiter.dependency(60, 60))])
async def refresh_legacy_session(
    request: Request,
    response: Response,
    service: AuthService = Depends(_service),
):
    return await _refresh_session(request, response, service, None)


@router.post("/logout")
async def logout(
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    user: User = Depends(get_current_user),
    tab_id: UUID | None = Header(default=None, alias="X-Auth-Tab-Id"),
    service: AuthService = Depends(_service),
):
    session_id = current_session_id(credentials)
    await service.logout(user, session_id)
    _delete_refresh_cookie(response, tab_id)
    return success(message="Signed out")


@router.post("/logout-all")
async def logout_all(
    response: Response,
    user: User = Depends(get_current_user),
    tab_id: UUID | None = Header(default=None, alias="X-Auth-Tab-Id"),
    service: AuthService = Depends(_service),
):
    await service.logout_all(user)
    _delete_refresh_cookie(response, tab_id)
    return success(message="Signed out of all devices")


@router.get("/me")
async def get_me(user: User = Depends(get_current_user)):
    return success({"user": _user_data(user)})


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limiter.dependency(5, 3600))],
)
async def create_user(
    payload: UserCreate,
    actor: User | None = Depends(_optional_actor),
    service: AuthService = Depends(_registration_service),
    session: AsyncSession = Depends(get_db),
):
    if actor is None:
        if payload.isadmin:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "Authentication is required to create administrator accounts",
            )
        user, _ = await service.register(
            full_name=payload.username,
            email=str(payload.email),
            password=payload.password,
        )
    else:
        if actor.role not in {"ADMIN", "SUPER_ADMIN"}:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        user = await UserService(session).create_user(
            username=payload.username,
            email=str(payload.email),
            password=payload.password,
            isadmin=payload.isadmin,
            actor=actor,
        )
    return success({"user": _managed_user_data(user)}, "User created")


@router.get("/users/{user_id}")
async def get_user(
    user_id: UUID,
    actor: User = Depends(admin_access),
    session: AsyncSession = Depends(get_db),
):
    user = await UserService(session).get_user(user_id, actor)
    return success({"user": _managed_user_data(user)})

@router.post("/forgot-password", dependencies=[Depends(auth_rate_limiter.dependency(5, 3600))])
async def forgot_password(
    payload: ForgotPasswordRequest,
    service: AuthService = Depends(_service),
):
    await service.request_password_reset(str(payload.email))
    return success(message="If an account exists for this email, a reset link has been sent")


@router.post("/reset-password", dependencies=[Depends(auth_rate_limiter.dependency(10, 3600))])
async def reset_password(payload: ResetPasswordRequest, service: AuthService = Depends(_password_service)):
    await service.reset_password(payload.token, payload.password)
    return success(message="Password updated")


@router.post("/verify-email")
async def verify_email(payload: VerifyEmailRequest, service: AuthService = Depends(_service)):
    await service.verify_email(payload.token)
    return success(message="Account registered successfully")
