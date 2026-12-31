import uuid

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import user
from app.core.audit_context import AuditContext
from app.core.audit_events import AuditEventType, AuditStatus
from app.services.audit_service import AuditService
from app.core.config import settings
from app.core.security import create_access_token
from app.core.token_utils import generate_refresh_token, hash_refresh_token
from app.models.user import User
from app.repositories.session_repository import SessionRepository
from app.schemas.auth import TokenResponse


class TokenService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.session_repository = SessionRepository(db)

    async def create_login_session(
        self,
        user_id: uuid.UUID,
        device_name: str | None = None,
        ip_address: str | None = None,
        context: AuditContext | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:

        now = datetime.now(timezone.utc)

        expires_at = now + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)

        try:
            session = await self.session_repository.create_session(
                user_id=user_id,
                expires_at=expires_at,
                device_name=device_name,
                ip_address=ip_address,
                user_agent=user_agent,
            )

            raw_refresh_token = generate_refresh_token()

            await self.session_repository.create_refresh_token(
                session_id=session.id,
                token_hash=hash_refresh_token(raw_refresh_token),
                expires_at=expires_at,
            )
            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.LOGIN_SUCCESS,
                status=AuditStatus.SUCCESS,
                actor_user_id=user_id,
                session_id=session.id,
                description="Successful login",
                context=context,
            )

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        access_token = create_access_token(user_id=user_id, session_id=session.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=(settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60),
        )

    async def refresh_access_token(
        self,
        raw_refresh_token: str,
        context: AuditContext | None = None,
    ) -> TokenResponse:

        now = datetime.now(timezone.utc)
        token_hash = hash_refresh_token(raw_refresh_token)

        try:
            stored_token = await self.session_repository.get_refresh_token_for_update(
                token_hash
            )

            if stored_token is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token",
                )

            session = await self.session_repository.get_session_for_update(
                stored_token.session_id
            )

            if session is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session"
                )

            # Replay detection
            if stored_token.used_at is not None:
                session.revoked_at = now
                await AuditService.add_event(
                    db=self.db,
                    event_type=AuditEventType.REFRESH_TOKEN_REUSE,
                    status=AuditStatus.FAILURE,
                    actor_user_id=session.user_id,
                    session_id=session.id,
                    description="Refresh token reuse detected",
                    context=context,
                )
                await self.db.commit()

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Refresh token reuse detected",
                )

            if (
                stored_token.revoked_at is not None
                or stored_token.expires_at <= now
                or session.revoked_at is not None
                or session.expires_at <= now
            ):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Expired or revoked refresh token",
                )

            user_result = await self.db.execute(
                select(User).where(User.id == session.user_id)
            )

            user = user_result.scalar_one_or_none()

            if user is None or not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="User is inactive"
                )

            if user.locked_until is not None and user.locked_until > now:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is locked"
                )

            new_refresh_token = generate_refresh_token()

            new_token_record = await self.session_repository.create_refresh_token(
                session_id=session.id,
                token_hash=hash_refresh_token(new_refresh_token),
                expires_at=session.expires_at,
            )

            stored_token.used_at = now
            stored_token.replaced_by_id = new_token_record.id

            session.last_activity_at = now

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.TOKEN_REFRESHED,
                status=AuditStatus.SUCCESS,
                actor_user_id=session.user_id,
                session_id=session.id,
                description="Access token refreshed",
                context=context,
            )

            await self.db.commit()

        except HTTPException:
            await self.db.rollback()
            raise

        except Exception:
            await self.db.rollback()
            raise

        access_token = create_access_token(
            user_id=session.user_id, session_id=session.id
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=(settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60),
        )

    async def logout(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        context: AuditContext | None = None,
    ) -> None:

        now = datetime.now(timezone.utc)

        try:
            await self.session_repository.revoke_session(
                session_id=session_id, user_id=user_id, now=now
            )

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.LOGOUT,
                status=AuditStatus.SUCCESS,
                actor_user_id=user_id,
                session_id=session_id,
                description="Session revoked by user",
                context=context,
            )

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

    async def logout_all(self, user_id: uuid.UUID) -> None:

        now = datetime.now(timezone.utc)

        try:
            await self.session_repository.revoke_all_sessions(user_id=user_id, now=now)

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise
