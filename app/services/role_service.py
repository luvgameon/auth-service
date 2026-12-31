import uuid

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import app
from app.models.role import Role
from app.repositories.role_repository import RoleRepository
from app.repositories.application_repository import ApplicationRepository
from app.schemas.role import RoleCreate


class RoleService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = RoleRepository(db)
        self.application_repository = ApplicationRepository(db)

    async def create(self, request: RoleCreate):

        application = await self.application_repository.get_by_id(
            request.application_id
        )

        if application is None or not application.is_active:
            raise HTTPException(404, "Active application not found")

        existing = await self.repository.get_by_code(
            request.application_id, request.code
        )

        if existing:
            raise HTTPException(409, "Role already exists")

        role = Role(**request.model_dump())

        try:
            await self.repository.create(role)
            await self.db.commit()
            await self.db.refresh(role)
            return role

        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(409, "Role already exists")

        except Exception:
            await self.db.rollback()
            raise

    async def get_by_id(self, role_id: uuid.UUID):
        role = await self.repository.get_by_id(role_id)

        if role is None:
            raise HTTPException(404, "Role not found")

        return role

    async def list_all(self, application_id: uuid.UUID, offset: int, limit: int):
        return await self.repository.list_all(application_id, offset, limit)
