import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import HTTPException, status

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password

from app.core.audit_events import (
    AuditEventType,
    AuditStatus,
)

from app.models.user import User
from app.models.password_reset_token import PasswordResetToken

from app.repositories.password_reset_repository import PasswordResetRepository

from app.services.audit_service import AuditService
from app.services.email_service import EmailService


class PasswordResetService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

        self.repository = PasswordResetRepository(db)

    @staticmethod
    def hash_token(token: str) -> str:

        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    async def forgot_password(
        self,
        email: str,
    ) -> None:

        result = await self.db.execute(select(User).where(User.email == email))

        user = result.scalar_one_or_none()

        # Prevent account enumeration.
        if user is None or not user.is_active:
            return

        raw_token = secrets.token_urlsafe(48)

        token_hash = self.hash_token(raw_token)

        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
        )

        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

        try:
            await self.repository.create(reset_token)

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.PASSWORD_RESET_REQUESTED,
                status=AuditStatus.SUCCESS,
                actor_user_id=user.id,
                description="Password reset requested",
            )

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        query = urlencode({"token": raw_token})

        # A URL fragment is never sent to the server, so the token stays out of logs.
        reset_link = f"{settings.FRONTEND_RESET_URL}#{query}"

        await EmailService.send_password_reset_email(
            recipient=user.email,
            reset_link=reset_link,
        )

    async def reset_password(
        self,
        token: str,
        new_password: str,
    ) -> None:

        token_hash = self.hash_token(token)

        now = datetime.now(timezone.utc)

        try:
            reset_token = await self.repository.get_token_for_update(token_hash)

            if (
                reset_token is None
                or reset_token.used_at is not None
                or reset_token.expires_at <= now
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid or expired reset token",
                )

            user_result = await self.db.execute(
                select(User).where(User.id == reset_token.user_id).with_for_update()
            )

            user = user_result.scalar_one_or_none()

            if user is None or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid or expired reset token",
                )

            user.password_hash = hash_password(new_password)

            user.failed_login_attempts = 0
            user.locked_until = None

            reset_token.used_at = now

            await self.repository.revoke_all_sessions(
                user_id=user.id,
                now=now,
            )

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.PASSWORD_RESET_COMPLETED,
                status=AuditStatus.SUCCESS,
                actor_user_id=user.id,
                description="Password reset completed",
            )

            await self.db.commit()

        except HTTPException:
            await self.db.rollback()
            raise

        except Exception:
            await self.db.rollback()
            raise
