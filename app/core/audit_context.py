import uuid
from dataclasses import dataclass

from fastapi import Request


@dataclass(frozen=True)
class AuditContext:

    request_id: str
    ip_address: str | None
    user_agent: str | None


def get_audit_context(request: Request) -> AuditContext:

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    if not request_id:
        request_id = str(uuid.uuid4())

    ip_address = request.client.host if request.client else None

    user_agent = request.headers.get("user-agent")

    if user_agent:
        user_agent = user_agent[:500]

    return AuditContext(
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
