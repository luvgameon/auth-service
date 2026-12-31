import uuid

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Request,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.admin import require_iam_admin

from app.core.audit_context import get_audit_context

from app.core.dependencies import (
    AuthenticatedSession,
    get_authenticated_session,
)

from app.db.session import get_db

from app.schemas.rbac import (
    RolePermissionAssignRequest,
    UserRoleAssignRequest,
    AssignmentResponse,
)

from app.services.rbac_service import RBACService

router = APIRouter(
    prefix="/api/v1",
    tags=["RBAC Management"],
    dependencies=[Depends(require_iam_admin)],
)


@router.post(
    "/roles/{role_id}/permissions",
    response_model=AssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assign_permission(
    role_id: uuid.UUID,
    request: RolePermissionAssignRequest,
    http_request: Request,
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = RBACService(db)

    await service.assign_permission_to_role(
        role_id=role_id,
        permission_id=request.permission_id,
        actor_user_id=auth.user.id,
        context=get_audit_context(http_request),
    )

    return AssignmentResponse(message="Permission assigned successfully")


@router.post(
    "/users/{user_id}/roles",
    response_model=AssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assign_role(
    user_id: uuid.UUID,
    request: UserRoleAssignRequest,
    http_request: Request,
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = RBACService(db)

    await service.assign_role_to_user(
        user_id=user_id,
        role_id=request.role_id,
        actor_user_id=auth.user.id,
        context=get_audit_context(http_request),
    )

    return AssignmentResponse(message="Role assigned successfully")
