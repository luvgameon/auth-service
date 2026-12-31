import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.admin import require_iam_admin
from app.db.session import get_db
from app.schemas.role import RoleCreate, RoleResponse
from app.services.role_service import RoleService


router = APIRouter(
    prefix="/api/v1/roles",
    tags=["Roles"],
    dependencies=[Depends(require_iam_admin)]
)


@router.post(
    "",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_role(
    request: RoleCreate,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await RoleService(db).create(request)


@router.get("", response_model=list[RoleResponse])
async def list_roles(
    application_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20
):
    return await RoleService(db).list_all(
        application_id, offset, limit
    )


@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    return await RoleService(db).get_by_id(role_id)