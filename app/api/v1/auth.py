from typing_extensions import Annotated

from fastapi import APIRouter, Depends, status
from app.schemas.auth import LoginRequest, TokenResponse

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.user import UserRegisterRequest, UserResponse
from app.services.auth_service import AuthService

from app.core.dependencies import AuthenticatedSession, get_authenticated_session

from app.schemas.auth import RefreshTokenRequest, TokenResponse, LogoutResponse

from app.services.token_service import TokenService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register_user(
    request: UserRegisterRequest, db: AsyncSession = Depends(get_db)
):

    service = AuthService(db)

    return await service.register_user(request)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login_user(request: LoginRequest, db: AsyncSession = Depends(get_db)):

    service = AuthService(db)

    return await service.login_user(request)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest, db: AsyncSession = Depends(get_db)
):

    service = TokenService(db)

    return await service.refresh_access_token(request.refresh_token)


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    auth: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
):

    service = TokenService(db)

    await service.logout(user_id=auth.user.id, session_id=auth.session_id)

    return LogoutResponse(message="Logged out successfully")


@router.post("/logout-all", response_model=LogoutResponse)
async def logout_all(
    auth: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
    db: Annotated[AsyncSession, Depends(get_db)],
):

    service = TokenService(db)

    await service.logout_all(user_id=auth.user.id)

    return LogoutResponse(message="Logged out from all devices successfully")
