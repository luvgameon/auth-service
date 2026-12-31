import uuid

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.permission import Permission
from app.repositories.permission_repository import PermissionRepository
from app.repositories.application_repository import ApplicationRepository
from app.schemas.permission import PermissionCreate


class PermissionService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = PermissionRepository(db)
        self.application_repository = ApplicationRepository(db)

    async def create(self, request: PermissionCreate):

        application = await self.application_repository.get_by_id(
            request.application_id
        )

        if application is None or not application.is_active:
            raise HTTPException(404, "Active application not found")

        existing = await self.repository.get_by_code(
            request.application_id, request.code
        )

        if existing:
            raise HTTPException(409, "Permission already exists")

        permission = Permission(**request.model_dump())

        try:
            await self.repository.create(permission)
            await self.db.commit()
            await self.db.refresh(permission)
            return permission

        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(409, "Permission already exists")

        except Exception:
            await self.db.rollback()
            raise

    async def get_by_id(self, permission_id: uuid.UUID):
        permission = await self.repository.get_by_id(permission_id)

        if permission is None:
            raise HTTPException(404, "Permission not found")

        return permission

    async def list_all(self, application_id: uuid.UUID, offset: int, limit: int):
        return await self.repository.list_all(application_id, offset, limit)
