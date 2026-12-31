import uuid

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_context import AuditContext
from app.core.audit_events import (
    AuditEventType,
    AuditStatus,
)

from app.repositories.session_management_repository import SessionManagementRepository

from app.schemas.session import (
    SessionResponse,
    SessionSummaryResponse,
)

from app.services.audit_service import AuditService


class SessionManagementService:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

        self.repository = SessionManagementRepository(db)

    @staticmethod
    def _to_response(
        session,
        current_session_id: uuid.UUID,
    ) -> SessionResponse:

        now = datetime.now(timezone.utc)

        return SessionResponse(
            id=session.id,
            device_id=session.device_id,
            device_name=session.device_name,
            user_agent=session.user_agent,
            ip_address=session.ip_address,
            created_at=session.created_at,
            last_activity_at=session.last_activity_at,
            expires_at=session.expires_at,
            is_current=session.id == current_session_id,
            is_active=(session.revoked_at is None and session.expires_at > now),
        )

    async def list_sessions(
        self,
        user_id: uuid.UUID,
        current_session_id: uuid.UUID,
    ) -> list[SessionResponse]:
        sessions = await self.repository.list_user_sessions(user_id)

        return [self._to_response(session, current_session_id) for session in sessions]

    async def get_current_session(
        self,
        user_id: uuid.UUID,
        current_session_id: uuid.UUID,
    ) -> SessionResponse:

        session = await self.repository.get_user_session(
            user_id,
            current_session_id,
        )

        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        return self._to_response(
            session,
            current_session_id,
        )

    async def revoke_session(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        context: AuditContext,
    ) -> None:

        now = datetime.now(timezone.utc)

        try:
            revoked = await self.repository.revoke_session(
                user_id,
                session_id,
                now,
            )

            if not revoked:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Active session not found",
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

    async def revoke_other_sessions(
        self,
        user_id: uuid.UUID,
        current_session_id: uuid.UUID,
        context: AuditContext,
    ) -> int:

        now = datetime.now(timezone.utc)

        try:
            count = await self.repository.revoke_other_sessions(
                user_id,
                current_session_id,
                now,
            )

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.LOGOUT_ALL,
                status=AuditStatus.SUCCESS,
                actor_user_id=user_id,
                session_id=current_session_id,
                description="Other sessions revoked",
                metadata={"revoked_session_count": count},
                context=context,
            )

            await self.db.commit()

            return count

        except Exception:
            await self.db.rollback()
            raise

    async def rename_session(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        device_name: str,
    ) -> None:

        session = await self.repository.get_user_session(
            user_id,
            session_id,
        )

        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found",
            )

        session.device_name = device_name.strip()

        await self.db.commit()

    async def get_summary(
        self,
        user_id: uuid.UUID,
    ) -> SessionSummaryResponse:

        sessions = await self.repository.list_user_sessions(user_id)

        now = datetime.now(timezone.utc)

        active = sum(1 for s in sessions if s.revoked_at is None and s.expires_at > now)

        revoked = sum(1 for s in sessions if s.revoked_at is not None)

        expired = sum(
            1 for s in sessions if s.revoked_at is None and s.expires_at <= now
        )

        return SessionSummaryResponse(
            total_sessions=len(sessions),
            active_sessions=active,
            revoked_sessions=revoked,
            expired_sessions=expired,
        )
