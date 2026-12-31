import uuid

from sqlalchemy import (
    func,
    select,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, audit_log: AuditLog) -> AuditLog:

        self.db.add(audit_log)

        await self.db.flush()

        return audit_log

    async def search(
        self,
        actor_user_id: uuid.UUID | None = None,
        target_user_id: uuid.UUID | None = None,
        event_type: str | None = None,
        application_code: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[AuditLog], int]:

        filters = []

        if actor_user_id is not None:
            filters.append(AuditLog.actor_user_id == actor_user_id)

        if target_user_id is not None:
            filters.append(AuditLog.target_user_id == target_user_id)

        if event_type is not None:
            filters.append(AuditLog.event_type == event_type)

        if application_code is not None:
            filters.append(AuditLog.application_code == application_code)

        count_statement = select(func.count()).select_from(AuditLog).where(*filters)

        total = (await self.db.execute(count_statement)).scalar_one()

        statement = (
            select(AuditLog)
            .where(*filters)
            .order_by(
                AuditLog.created_at.desc(),
                AuditLog.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )

        result = await self.db.execute(statement)

        return list(result.scalars().all()), total
