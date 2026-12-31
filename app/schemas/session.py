import uuid

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class SessionResponse(BaseModel):

    id: uuid.UUID
    device_id: uuid.UUID

    device_name: str | None
    user_agent: str | None
    ip_address: str | None

    created_at: datetime
    last_activity_at: datetime | None
    expires_at: datetime

    is_current: bool
    is_active: bool

    model_config = ConfigDict(
        from_attributes=True
    )


class SessionRenameRequest(BaseModel):

    device_name: str = Field(
        min_length=2,
        max_length=100,
    )


class SessionSummaryResponse(BaseModel):

    total_sessions: int
    active_sessions: int
    revoked_sessions: int
    expired_sessions: int


class SessionActionResponse(BaseModel):

    message: str