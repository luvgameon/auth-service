import uuid

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class AuditLogResponse(BaseModel):

    id: uuid.UUID

    actor_user_id: uuid.UUID | None
    target_user_id: uuid.UUID | None
    session_id: uuid.UUID | None

    event_type: str
    status: str

    application_code: str | None

    resource_type: str | None
    resource_id: str | None

    ip_address: str | None
    user_agent: str | None
    request_id: str | None

    description: str | None

    event_metadata: dict | None

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AuditLogPage(BaseModel):

    items: list[AuditLogResponse]

    total: int = Field(ge=0)

    offset: int = Field(ge=0)

    limit: int = Field(ge=1, le=100)