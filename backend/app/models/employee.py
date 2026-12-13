import uuid
import datetime
from sqlalchemy import String, Boolean, DateTime, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class Employee(Base):
    """
    Internal Bank Staff Entity.
    Supports Role-Based Access Control (RBAC): ADMIN, MANAGER, TELLER, AUDITOR.
    """
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint(
            "role IN ('ADMIN', 'MANAGER', 'TELLER', 'AUDITOR')",
            name="chk_employee_role"
        ),
        Index("idx_employees_username", "username"),
        Index("idx_employees_email", "email"),
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="TELLER", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    audit_logs: Mapped[list["AuditLog"]] = relationship("AuditLog", back_populates="employee")
    approved_loans: Mapped[list["Loan"]] = relationship("Loan", back_populates="approved_by_staff")
