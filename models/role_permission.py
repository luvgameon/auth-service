import uuid

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.permission import Permission
    from app.models.role import Role


class RolePermission(Base):

    __tablename__ = "role_permissions"

    __table_args__ = (
        UniqueConstraint(
            "role_id",
            "permission_id",
            name="uq_role_permissions_role_permission",
        ),
        ForeignKeyConstraint(
            ["role_id", "application_id"],
            ["roles.id", "roles.application_id"],
            name="fk_role_permissions_role_application",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["permission_id", "application_id"],
            ["permissions.id", "permissions.application_id"],
            name="fk_role_permissions_permission_application",
            ondelete="CASCADE",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    permission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    role: Mapped["Role"] = relationship(
        back_populates="role_permissions",
        foreign_keys=[role_id],
        primaryjoin="RolePermission.role_id == Role.id",
    )

    permission: Mapped["Permission"] = relationship(
        back_populates="role_permissions",
        foreign_keys=[permission_id],
        primaryjoin="RolePermission.permission_id == Permission.id",
    )