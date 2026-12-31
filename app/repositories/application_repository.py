import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application


class ApplicationRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, application_id: uuid.UUID):
        return await self.db.get(Application, application_id)

    async def get_by_code(self, code: str):
        result = await self.db.execute(
            select(Application).where(Application.code == code)
        )
        return result.scalar_one_or_none()

    async def list_all(self, offset: int, limit: int):
        result = await self.db.execute(
            select(Application)
            .order_by(Application.code)
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()

    async def create(self, application: Application):
        self.db.add(application)
        await self.db.flush()
        return application