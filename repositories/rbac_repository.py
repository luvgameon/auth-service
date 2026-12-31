import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import Application
from app.models.role import Role
from app.models.permission import Permission
from app.models.user import User
from app.models.user_role import UserRole
from app.models.role_permission import RolePermission


class RBACRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user(self, user_id: uuid.UUID):
        return await self.db.get(User, user_id)

    async def get_role(self, role_id: uuid.UUID):
        return await self.db.get(Role, role_id)

    async def get_permission(self, permission_id: uuid.UUID):
        return await self.db.get(Permission, permission_id)

    async def get_application_by_code(self, code: str):
        result = await self.db.execute(
            select(Application).where(Application.code == code)
        )
        return result.scalar_one_or_none()

    async def get_user_role(self, user_id: uuid.UUID, role_id: uuid.UUID):
        result = await self.db.execute(
            select(UserRole).where(
                UserRole.user_id == user_id, UserRole.role_id == role_id
            )
        )
        return result.scalar_one_or_none()

    async def get_role_permission(self, role_id: uuid.UUID, permission_id: uuid.UUID):
        result = await self.db.execute(
            select(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id,
            )
        )
        return result.scalar_one_or_none()

    async def has_permission(
        self, user_id: uuid.UUID, application_code: str, permission_code: str
    ) -> bool:

        statement = (
            select(Permission.id)
            .join(Application, Permission.application_id == Application.id)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(
                UserRole.user_id == user_id,
                Application.code == application_code,
                Permission.code == permission_code,
                Application.is_active.is_(True),
                Role.is_active.is_(True),
                Permission.is_active.is_(True),
                Role.application_id == Application.id,
                RolePermission.application_id == Application.id,
            )
            .limit(1)
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none() is not None
