import uuid

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import UserSession


class SessionManagementRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def list_user_sessions(
        self,
        user_id: uuid.UUID,
    ) -> list[UserSession]:

        result = await self.db.execute(
            select(UserSession)
            .where(UserSession.user_id == user_id)
            .order_by(UserSession.created_at.desc())
        )

        return list(result.scalars().all())

    async def get_user_session(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
    ) -> UserSession | None:

        result = await self.db.execute(
            select(UserSession).where(
                UserSession.id == session_id,
                UserSession.user_id == user_id,
            )
        )

        return result.scalar_one_or_none()

    async def revoke_session(
        self,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        now: datetime,
    ) -> bool:

        result = await self.db.execute(
            update(UserSession)
            .where(
                UserSession.id == session_id,
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
            .values(
                revoked_at=now,
                revoked_reason="USER_REVOKED",
            )
        )

        return result.rowcount > 0

    async def revoke_other_sessions(
        self,
        user_id: uuid.UUID,
        current_session_id: uuid.UUID,
        now: datetime,
    ) -> int:

        result = await self.db.execute(
            update(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.id != current_session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(
                revoked_at=now,
                revoked_reason="LOGOUT_OTHER_DEVICES",
            )
        )

        return result.rowcount
