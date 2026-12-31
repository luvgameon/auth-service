import uuid

from pydantic import BaseModel


class RolePermissionAssignRequest(BaseModel):
    permission_id: uuid.UUID


class UserRoleAssignRequest(BaseModel):
    role_id: uuid.UUID


class AssignmentResponse(BaseModel):
    message: str
