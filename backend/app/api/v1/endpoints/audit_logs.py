import uuid
import math
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams, RequireRole
from backend.app.models.employee import Employee
from backend.app.schemas.audit_log import AuditLogResponse
from backend.app.schemas.common import PaginatedResponse
from backend.app.repositories.audit_log_repository import audit_log_repo

router = APIRouter()


@router.get(
    "/",
    response_model=PaginatedResponse[AuditLogResponse],
    dependencies=[Depends(RequireRole(["AUDITOR", "ADMIN"]))],
)
def list_audit_trail(
    entity_type: str | None = Query(None, description="CUSTOMER, ACCOUNT, LOAN, EMPLOYEE, TRANSFER"),
    entity_id: str | None = Query(None, description="Target entity ID"),
    employee_id: uuid.UUID | None = Query(None, description="Acting staff ID"),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    current_staff: Employee = Depends(RequireRole(["AUDITOR", "ADMIN"])),
):
    """
    Access Regulatory Audit Trail:
    - Strictly restricted to AUDITOR and ADMIN roles.
    - Inspects before-and-after JSON snapshots, IPs, and administrative actors.
    """
    total = audit_log_repo.count_logs(
        db, entity_type=entity_type, entity_id=entity_id, employee_id=employee_id
    )
    logs = audit_log_repo.filter_logs(
        db,
        entity_type=entity_type,
        entity_id=entity_id,
        employee_id=employee_id,
        skip=pagination.skip,
        limit=pagination.limit,
    )
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    return PaginatedResponse[AuditLogResponse](
        items=[AuditLogResponse.model_validate(l) for l in logs],
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )
