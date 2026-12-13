import uuid
import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    log_id: uuid.UUID
    employee_id: uuid.UUID | None = None
    action: str
    entity_type: str
    entity_id: str
    old_values: dict[str, Any] | None = None
    new_values: dict[str, Any] | None = None
    ip_address: str | None = None
    timestamp: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
