import uuid

from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Request,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_context import get_audit_context

from app.core.dependencies import (
    AuthenticatedSession,
    get_authenticated_session,
)

from app.db.session import get_db

from app.schemas.session import (
    SessionResponse,
    SessionRenameRequest,
    SessionSummaryResponse,
    SessionActionResponse,
)

from app.services.session_management_service import SessionManagementService

router = APIRouter(
    prefix="/api/v1/sessions",
    tags=["Session Management"],
)


@router.get(
    "",
    response_model=list[SessionResponse],
)
async def list_sessions(
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    return await service.list_sessions(
        user_id=auth.user.id,
        current_session_id=auth.session_id,
    )


@router.get(
    "/current",
    response_model=SessionResponse,
)
async def get_current_session(
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    return await service.get_current_session(
        user_id=auth.user.id,
        current_session_id=auth.session_id,
    )


@router.get(
    "/summary",
    response_model=SessionSummaryResponse,
)
async def get_session_summary(
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    return await service.get_summary(
        user_id=auth.user.id,
    )


@router.delete(
    "/others",
    response_model=SessionActionResponse,
)
async def logout_other_devices(
    request: Request,
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    count = await service.revoke_other_sessions(
        user_id=auth.user.id,
        current_session_id=auth.session_id,
        context=get_audit_context(request),
    )

    return SessionActionResponse(message=f"{count} other sessions revoked")


@router.delete(
    "/{session_id}",
    response_model=SessionActionResponse,
)
async def revoke_session(
    session_id: uuid.UUID,
    request: Request,
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    await service.revoke_session(
        user_id=auth.user.id,
        session_id=session_id,
        context=get_audit_context(request),
    )

    return SessionActionResponse(message="Session revoked successfully")


@router.patch(
    "/{session_id}/name",
    response_model=SessionActionResponse,
)
async def rename_session(
    session_id: uuid.UUID,
    request: SessionRenameRequest,
    auth: Annotated[
        AuthenticatedSession,
        Depends(get_authenticated_session),
    ],
    db: Annotated[
        AsyncSession,
        Depends(get_db),
    ],
):

    service = SessionManagementService(db)

    await service.rename_session(
        user_id=auth.user.id,
        session_id=session_id,
        device_name=request.device_name,
    )

    return SessionActionResponse(message="Device renamed successfully")
