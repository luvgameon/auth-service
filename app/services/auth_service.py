from fastapi import HTTPException, status

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRegisterRequest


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
