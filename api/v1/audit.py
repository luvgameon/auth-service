import uuid

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_permission
from app.db.session import get_db

from app.repositories.audit_repository import AuditRepository

from app.schemas.audit import (
    AuditLogResponse,
    AuditLogPage,
)

router = APIRouter(
    prefix="/api/v1/audit",
    tags=["Audit Logs"],
    dependencies=[Depends(require_permission("IAM", "AUDIT_READ"))],
)


@router.get(
    "/logs",
    response_model=AuditLogPage,
)
async def get_audit_logs(
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
    actor_user_id: uuid.UUID | None = None,
    target_user_id: uuid.UUID | None = None,
    event_type: str | None = None,
    application_code: str | None = None,
    offset: Annotated[
        int,
        Query(ge=0),
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 50,
):

    repository = AuditRepository(db)

    items, total = await repository.search(
        actor_user_id=actor_user_id,
        target_user_id=target_user_id,
        event_type=event_type,
        application_code=application_code,
        offset=offset,
        limit=limit,
    )

    return AuditLogPage(
        items=[AuditLogResponse.model_validate(item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )
