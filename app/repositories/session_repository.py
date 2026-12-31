import uuid

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import UserSession
from app.models.refresh_token import RefreshToken


class SessionRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_session(
        self,
        user_id: uuid.UUID,
        expires_at: datetime,
        device_name: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:

        session = UserSession(
            user_id=user_id,
            expires_at=expires_at,
            device_name=device_name,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        self.db.add(session)
        await self.db.flush()

        return session

    async def create_refresh_token(
        self, session_id: uuid.UUID, token_hash: str, expires_at: datetime
    ) -> RefreshToken:

        token = RefreshToken(
            session_id=session_id, token_hash=token_hash, expires_at=expires_at
        )

        self.db.add(token)
        await self.db.flush()

        return token

    async def get_refresh_token_for_update(
        self, token_hash: str
    ) -> RefreshToken | None:

        result = await self.db.execute(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )

        return result.scalar_one_or_none()

    async def get_session_for_update(self, session_id: uuid.UUID) -> UserSession | None:

        result = await self.db.execute(
            select(UserSession).where(UserSession.id == session_id).with_for_update()
        )

        return result.scalar_one_or_none()

    async def revoke_session(
        self, session_id: uuid.UUID, user_id: uuid.UUID, now: datetime
    ) -> None:

        await self.db.execute(
            update(UserSession)
            .where(
                UserSession.id == session_id,
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

    async def revoke_all_sessions(self, user_id: uuid.UUID, now: datetime) -> None:

        await self.db.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
