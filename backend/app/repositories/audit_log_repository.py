import uuid
from typing import Any, Sequence
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from backend.app.models.audit_log import AuditLog
from backend.app.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog, dict, dict]):
    def log_event(
        self,
        db: Session,
        *,
        action: str,
        entity_type: str,
        entity_id: str,
        employee_id: uuid.UUID | None = None,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        log_entry = AuditLog(
            employee_id=employee_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
        )
        db.add(log_entry)
        db.flush()
        return log_entry

    def filter_logs(
        self,
        db: Session,
        *,
        entity_type: str | None = None,
        entity_id: str | None = None,
        employee_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[AuditLog]:
        stmt = select(AuditLog)
        conditions = []
        if entity_type:
            conditions.append(AuditLog.entity_type == entity_type)
        if entity_id:
            conditions.append(AuditLog.entity_id == str(entity_id))
        if employee_id:
            conditions.append(AuditLog.employee_id == employee_id)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        stmt = stmt.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit)
        return db.execute(stmt).scalars().all()

    def count_logs(
        self,
        db: Session,
        *,
        entity_type: str | None = None,
        entity_id: str | None = None,
        employee_id: uuid.UUID | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(AuditLog)
        conditions = []
        if entity_type:
            conditions.append(AuditLog.entity_type == entity_type)
        if entity_id:
            conditions.append(AuditLog.entity_id == str(entity_id))
        if employee_id:
            conditions.append(AuditLog.employee_id == employee_id)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        return db.execute(stmt).scalar() or 0


audit_log_repo = AuditLogRepository(AuditLog)
