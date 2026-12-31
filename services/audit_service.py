import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_events import (
    AuditEventType,
    AuditStatus,
)

from app.core.audit_context import AuditContext

from app.db.session import AsyncSessionLocal

from app.models.audit_log import AuditLog

from app.repositories.audit_repository import AuditRepository

logger = logging.getLogger(__name__)


class AuditService:

    @staticmethod
    async def add_event(
        db: AsyncSession,
        *,
        event_type: AuditEventType,
        status: AuditStatus,
        actor_user_id: uuid.UUID | None = None,
        target_user_id: uuid.UUID | None = None,
        session_id: uuid.UUID | None = None,
        application_code: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        description: str | None = None,
        metadata: dict | None = None,
        context: AuditContext | None = None,
    ) -> AuditLog:

        audit_log = AuditLog(
            actor_user_id=actor_user_id,
            target_user_id=target_user_id,
            session_id=session_id,
            event_type=event_type.value,
            status=status.value,
            application_code=application_code,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
            event_metadata=metadata,
            request_id=(context.request_id if context else None),
            ip_address=(context.ip_address if context else None),
            user_agent=(context.user_agent if context else None),
        )

        repository = AuditRepository(db)

        await repository.create(audit_log)

        return audit_log

    @staticmethod
    async def record_security_event(
        *,
        event_type: AuditEventType,
        status: AuditStatus,
        actor_user_id: uuid.UUID | None = None,
        target_user_id: uuid.UUID | None = None,
        session_id: uuid.UUID | None = None,
        application_code: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        description: str | None = None,
        metadata: dict | None = None,
        context: AuditContext | None = None,
    ) -> None:

        try:
            async with AsyncSessionLocal() as db:

                await AuditService.add_event(
                    db=db,
                    event_type=event_type,
                    status=status,
                    actor_user_id=actor_user_id,
                    target_user_id=target_user_id,
                    session_id=session_id,
                    application_code=application_code,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    description=description,
                    metadata=metadata,
                    context=context,
                )

                await db.commit()

        except Exception:
            logger.exception(
                "Audit persistence failed for event=%s",
                event_type.value,
            )
            raise
