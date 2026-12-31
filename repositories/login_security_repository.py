import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class LoginSecurityRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_for_update(
        self,
        email: str,
    ) -> User | None:

        result = await self.db.execute(
            select(User).where(User.email == email).with_for_update()
        )

        return result.scalar_one_or_none()

    async def record_failed_login(
        self,
        user: User,
        max_attempts: int,
        lock_minutes: int,
    ) -> None:

        now = datetime.now(timezone.utc)

        # Begin a new counting period after an expired lock.
        if user.locked_until is not None and user.locked_until <= now:
            user.failed_login_attempts = 0
            user.locked_until = None

        user.failed_login_attempts += 1

        if user.failed_login_attempts >= max_attempts:
            user.locked_until = now + timedelta(minutes=lock_minutes)

    async def record_successful_login(
        self,
        user: User,
    ) -> None:

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.now(timezone.utc)
