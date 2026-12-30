from fastapi import HTTPException, status

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models import user
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRegisterRequest
from datetime import datetime, timezone

from sqlalchemy import update

from app.core.config import settings
from app.core.security import create_access_token, verify_password

from app.schemas.auth import LoginRequest, TokenResponse
from app.services.token_service import TokenService


class AuthService:

    def __init__(self, db: AsyncSession):

        self.db = db
        self.user_repository = UserRepository(db)

    async def register_user(self, request: UserRegisterRequest) -> User:

        existing_user = await self.user_repository.get_by_email(request.email)

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
            )

        user = User(
            first_name=request.first_name,
            last_name=request.last_name,
            email=request.email,
            password_hash=hash_password(request.password),
            is_active=True,
            is_verified=False,
        )

        try:

            await self.user_repository.create(user)

            await self.db.commit()

            await self.db.refresh(user)

            return user

        except IntegrityError:

            await self.db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
            )

        except Exception:

            await self.db.rollback()
            raise

    async def login_user(self, request: LoginRequest) -> TokenResponse:

        user = await self.user_repository.get_by_email(request.email)

        invalid_credentials = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

        if user is None:
            raise invalid_credentials

        if not verify_password(request.password, user.password_hash):
            raise invalid_credentials

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled"
            )

        now = datetime.now(timezone.utc)

        if user.locked_until is not None and user.locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account is temporarily locked",
            )

        await self.db.execute(
            update(User).where(User.id == user.id).values(last_login_at=now)
        )

        await self.db.commit()

        from app.services.token_service import TokenService

        token_service = TokenService(self.db)

        return await token_service.create_login_session(user_id=user.id)
