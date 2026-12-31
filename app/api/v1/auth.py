from typing_extensions import Annotated

from fastapi import APIRouter, Depends, status
from app.schemas.auth import LoginRequest, TokenResponse

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_context import get_audit_context
from app.db.session import get_db
from app.schemas.user import UserRegisterRequest, UserResponse
from app.services.auth_service import AuthService

from app.core.dependencies import AuthenticatedSession, get_authenticated_session

from app.schemas.auth import RefreshTokenRequest, TokenResponse, LogoutResponse

from app.services.token_service import TokenService
from fastapi import Request

from app.core.redis_client import get_redis_client
from app.services.rate_limit_service import RateLimitService
from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    PasswordResetResponse,
)

from app.services.password_reset_service import PasswordResetService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register_user(
    request: UserRegisterRequest, db: AsyncSession = Depends(get_db)
):

    service = AuthService(db)

    return await service.register_user(request)


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login_user(
    request: LoginRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
    
):

    ip_address = http_request.client.host if http_request.client else "unknown"

    device_name = http_request.headers.get("user-agent", "unknown")[:255]
    user_agent = http_request.headers.get("user-agent","")[:500]

    rate_limit_service = RateLimitService(get_redis_client())

    await rate_limit_service.check_login_limits(
        ip_address=ip_address,
        email=request.email,
    )

    auth_service = AuthService(db)

    return await auth_service.login_user(
        request=request,
        ip_address=ip_address,
        device_name=device_name,
        user_agent=user_agent,
        context=get_audit_context(http_request),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):

    service = TokenService(db)

    return await service.refresh_access_token(
        request.refresh_token,
        context=get_audit_context(http_request),
    )


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    http_request: Request,
    auth: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
):

    service = TokenService(db)

    await service.logout(
        user_id=auth.user.id,
        session_id=auth.session_id,
        context=get_audit_context(http_request),
    )

    return LogoutResponse(message="Logged out successfully")


@router.post("/logout-all", response_model=LogoutResponse)
async def logout_all(
    auth: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
):

    service = TokenService(db)

    await service.logout_all(user_id=auth.user.id)

    return LogoutResponse(message="Logged out from all devices successfully")


@router.post(
    "/forgot-password",
    response_model=PasswordResetResponse,
)
async def forgot_password(
    request: ForgotPasswordRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
):

    ip_address = http_request.client.host if http_request.client else "unknown"

    rate_limit_service = RateLimitService(get_redis_client())

    await rate_limit_service.check_forgot_password_limits(
        ip_address=ip_address,
        email=request.email,
    )

    service = PasswordResetService(db)

    await service.forgot_password(email=request.email)

    return PasswordResetResponse(
        message=(
            "If the email is registered, password reset instructions will be sent."
        )
    )


@router.post(
    "/reset-password",
    response_model=PasswordResetResponse,
)
async def reset_password(
    request: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):

    service = PasswordResetService(db)

    await service.reset_password(
        token=request.token,
        new_password=request.new_password,
    )

    return PasswordResetResponse(message="Password reset successfully")
