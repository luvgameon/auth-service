import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permission import Permission


class PermissionRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, permission_id: uuid.UUID):
        return await self.db.get(Permission, permission_id)

    async def get_by_code(self, application_id: uuid.UUID, code: str):
        result = await self.db.execute(
            select(Permission).where(
                Permission.application_id == application_id, Permission.code == code
            )
        )
        return result.scalar_one_or_none()

    async def list_all(self, application_id: uuid.UUID, offset: int, limit: int):
        result = await self.db.execute(
            select(Permission)
            .where(Permission.application_id == application_id)
            .order_by(Permission.code)
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()

    async def create(self, permission: Permission):
        self.db.add(permission)
        await self.db.flush()
        return permission
