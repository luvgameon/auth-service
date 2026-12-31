from fastapi import HTTPException, status

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_context import AuditContext
from app.core.audit_events import AuditEventType, AuditStatus
from app.core.dependencies import authentication_exception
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
from app.services.audit_service import AuditService
from app.services.token_service import TokenService
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import verify_password
from app.repositories.login_security_repository import LoginSecurityRepository
from app.services.token_service import TokenService
from app.schemas.auth import LoginRequest, TokenResponse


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

    async def login_user(
        self,
        request: LoginRequest,
        ip_address: str | None = None,
        device_name: str | None = None,
        user_agent: str | None = None,
        context: AuditContext | None = None,
    ) -> TokenResponse:

        repository = LoginSecurityRepository(self.db)

        invalid_credentials = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

        try:
            user = await repository.get_user_for_update(request.email)

            if user is None:
                raise invalid_credentials

            now = datetime.now(timezone.utc)

            if not user.is_active:
                raise invalid_credentials

            if user.locked_until is not None and user.locked_until > now:
                raise invalid_credentials

            password_valid = verify_password(
                request.password,
                user.password_hash,
            )

            if not password_valid:

                await repository.record_failed_login(
                    user=user,
                    max_attempts=settings.MAX_FAILED_LOGIN_ATTEMPTS,
                    lock_minutes=settings.ACCOUNT_LOCK_MINUTES,
                )
                await AuditService.record_security_event(
                    event_type=AuditEventType.LOGIN_FAILED,
                    status=AuditStatus.FAILURE,
                    actor_user_id=user.id if user else None,
                    description="Invalid login credentials",
                    context=context,
                )

                await self.db.commit()

                raise invalid_credentials

            await repository.record_successful_login(user)

            token_service = TokenService(self.db)

            return await token_service.create_login_session(
                user_id=user.id,
                device_name=device_name,
                ip_address=ip_address,
                user_agent=user_agent,
                context=context,
            )

        except HTTPException:
            await self.db.rollback()
            raise

        except Exception:
            await self.db.rollback()
            raise
