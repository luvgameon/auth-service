import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.admin import require_iam_admin
from app.db.session import get_db
from app.schemas.permission import PermissionCreate, PermissionResponse
from app.services.permission_service import PermissionService

router = APIRouter(
    prefix="/api/v1/permissions",
    tags=["Permissions"],
    dependencies=[Depends(require_iam_admin)],
)


@router.post("", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    request: PermissionCreate, db: Annotated[AsyncSession, Depends(get_db)]
):
    return await PermissionService(db).create(request)


@router.get("", response_model=list[PermissionResponse])
async def list_permissions(
    application_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return await PermissionService(db).list_all(application_id, offset, limit)


@router.get("/{permission_id}", response_model=PermissionResponse)
async def get_permission(
    permission_id: uuid.UUID, db: Annotated[AsyncSession, Depends(get_db)]
):
    return await PermissionService(db).get_by_id(permission_id)
