from typing import Annotated, Callable

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthenticatedSession, get_authenticated_session
from app.db.session import get_db
from app.repositories.rbac_repository import RBACRepository


def require_permission(application_code: str, permission_code: str) -> Callable:

    application_code = application_code.strip().upper()
    permission_code = permission_code.strip().upper()

    async def permission_checker(
        auth: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
        db: Annotated[AsyncSession, Depends(get_db)],
    ) -> AuthenticatedSession:

        repository = RBACRepository(db)

        allowed = await repository.has_permission(
            user_id=auth.user.id,
            application_code=application_code,
            permission_code=permission_code,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
            )

        return auth

    return permission_checker
