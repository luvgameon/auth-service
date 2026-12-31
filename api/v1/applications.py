import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.admin import require_iam_admin
from app.db.session import get_db
from app.schemas.application import ApplicationCreate, ApplicationResponse
from app.services.application_service import ApplicationService


router = APIRouter(
    prefix="/api/v1/applications",
    tags=["Applications"],
    dependencies=[Depends(require_iam_admin)]
)


@router.post(
    "",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_application(
    request: ApplicationCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ApplicationService(db).create(request)


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20
):
    return await ApplicationService(db).list_all(offset, limit)


@router.get("/{application_id}", response_model=ApplicationResponse)
async def get_application(
    application_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await ApplicationService(db).get_by_id(application_id)