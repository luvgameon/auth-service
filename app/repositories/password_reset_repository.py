import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.password_reset_token import PasswordResetToken
from app.models.session import UserSession


class PasswordResetRepository:

    def __init__(
        self,
        db: AsyncSession,
    ):
        self.db = db

    async def create(
        self,
        token: PasswordResetToken,
    ) -> PasswordResetToken:

        self.db.add(token)

        await self.db.flush()

        return token

    async def get_token_for_update(
        self,
        token_hash: str,
    ) -> PasswordResetToken | None:

        result = await self.db.execute(
            select(PasswordResetToken)
            .where(PasswordResetToken.token_hash == token_hash)
            .with_for_update()
        )

        return result.scalar_one_or_none()

    async def revoke_all_sessions(
        self,
        user_id: uuid.UUID,
        now,
    ) -> None:

        await self.db.execute(
            update(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
