import uuid

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.repositories.application_repository import ApplicationRepository
from app.schemas.application import ApplicationCreate


class ApplicationService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = ApplicationRepository(db)

    async def create(self, request: ApplicationCreate):

        existing = await self.repository.get_by_code(request.code)

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Application code already exists",
            )

        application = Application(**request.model_dump())

        try:
            await self.repository.create(application)
            await self.db.commit()
            await self.db.refresh(application)
            return application

        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(
                status_code=409, detail="Application code already exists"
            )

        except Exception:
            await self.db.rollback()
            raise HTTPException(status_code=500, detail="Internal server error")

    async def get_by_id(self, application_id: uuid.UUID):
        application = await self.repository.get_by_id(application_id)

        if application is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Application not found"
            )

        return application

    async def list_all(self, offset: int, limit: int):
        return await self.repository.list_all(offset, limit)
