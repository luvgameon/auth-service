import uuid
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class PermissionCreate(BaseModel):
    application_id: uuid.UUID
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        value = value.strip().upper()

        if not value.replace("_", "").isalnum():
            raise ValueError("Invalid permission code")

        return value


class PermissionResponse(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    code: str
    name: str
    description: str | None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
