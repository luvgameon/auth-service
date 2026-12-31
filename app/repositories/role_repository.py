import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.role import Role


class RoleRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, role_id: uuid.UUID):
        return await self.db.get(Role, role_id)

    async def get_by_code(self, application_id: uuid.UUID, code: str):
        result = await self.db.execute(
            select(Role).where(Role.application_id == application_id, Role.code == code)
        )
        return result.scalar_one_or_none()

    async def list_all(self, application_id: uuid.UUID, offset: int, limit: int):
        result = await self.db.execute(
            select(Role)
            .where(Role.application_id == application_id)
            .order_by(Role.code)
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()

    async def create(self, role: Role):
        self.db.add(role)
        await self.db.flush()
        return role
