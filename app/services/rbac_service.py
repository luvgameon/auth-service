import uuid

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_context import AuditContext
from app.core.audit_events import (
    AuditEventType,
    AuditStatus,
)

from app.models.user_role import UserRole
from app.models.role_permission import RolePermission

from app.repositories.rbac_repository import RBACRepository
from app.services.audit_service import AuditService


class RBACService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = RBACRepository(db)

    async def assign_role_to_user(
        self,
        *,
        user_id: uuid.UUID,
        role_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        context: AuditContext,
    ) -> None:

        user = await self.repository.get_user(user_id)
        role = await self.repository.get_role(role_id)

        if user is None:
            raise HTTPException(404, "User not found")

        if role is None or not role.is_active:
            raise HTTPException(404, "Active role not found")

        existing = await self.repository.get_user_role(
            user_id,
            role_id,
        )

        if existing:
            raise HTTPException(409, "Role already assigned")

        try:
            assignment = UserRole(
                user_id=user_id,
                role_id=role_id,
            )

            self.db.add(assignment)

            await self.db.flush()

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.ROLE_ASSIGNED,
                status=AuditStatus.SUCCESS,
                actor_user_id=actor_user_id,
                target_user_id=user_id,
                application_code=None,
                resource_type="USER_ROLE",
                resource_id=str(assignment.id),
                metadata={
                    "role_id": str(role_id),
                },
                description="Role assigned to user",
                context=context,
            )

            await self.db.commit()

        except IntegrityError as exc:
            await self.db.rollback()

            raise HTTPException(409, "Role assignment conflict") from exc

        except Exception:
            await self.db.rollback()
            raise

    async def assign_permission_to_role(
        self,
        *,
        role_id: uuid.UUID,
        permission_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        context: AuditContext,
    ) -> None:

        role = await self.repository.get_role(role_id)
        permission = await self.repository.get_permission(permission_id)

        if role is None or not role.is_active:
            raise HTTPException(404, "Active role not found")

        if permission is None or not permission.is_active:
            raise HTTPException(404, "Active permission not found")

        if role.application_id != permission.application_id:
            raise HTTPException(
                400, "Role and permission belong to different applications"
            )

        existing = await self.repository.get_role_permission(
            role_id,
            permission_id,
        )

        if existing:
            raise HTTPException(409, "Permission already assigned")

        try:
            assignment = RolePermission(
                role_id=role_id,
                permission_id=permission_id,
                application_id=role.application_id,
            )

            self.db.add(assignment)

            await self.db.flush()

            await AuditService.add_event(
                db=self.db,
                event_type=AuditEventType.PERMISSION_ASSIGNED,
                status=AuditStatus.SUCCESS,
                actor_user_id=actor_user_id,
                resource_type="ROLE_PERMISSION",
                resource_id=str(assignment.id),
                metadata={
                    "role_id": str(role_id),
                    "permission_id": str(permission_id),
                },
                description="Permission assigned to role",
                context=context,
            )

            await self.db.commit()

        except IntegrityError as exc:
            await self.db.rollback()

            raise HTTPException(409, "Permission assignment conflict") from exc

        except Exception:
            await self.db.rollback()
            raise
