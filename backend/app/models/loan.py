import uuid
import datetime
from decimal import Decimal
from sqlalchemy import String, Numeric, Integer, Date, ForeignKey, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base, TimestampMixin


class Loan(Base, TimestampMixin):
    """
    Loan Application and Servicing Entity.
    Tracks borrower, disbursement account, interest, term, and approval workflow.
    """
    __tablename__ = "loans"
    __table_args__ = (
        CheckConstraint(
            "loan_type IN ('HOME', 'PERSONAL', 'AUTO', 'EDUCATION', 'BUSINESS')",
            name="chk_loan_type"
        ),
        CheckConstraint(
            "principal_amount > 0.00",
            name="chk_loan_principal_positive"
        ),
        CheckConstraint(
            "current_balance >= 0.00",
            name="chk_loan_balance_non_negative"
        ),
        CheckConstraint(
            "interest_rate >= 0.00 AND interest_rate <= 100.00",
            name="chk_loan_interest_rate"
        ),
        CheckConstraint(
            "term_months > 0",
            name="chk_loan_term_positive"
        ),
        CheckConstraint(
            "status IN ('APPLIED', 'APPROVED', 'REJECTED', 'DISBURSED', 'CLOSED')",
            name="chk_loan_status"
        ),
        Index("idx_loans_customer", "customer_id"),
        Index("idx_loans_account", "account_id"),
        Index("idx_loans_status", "status"),
        Index("idx_loans_number", "loan_number"),
    )

    loan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    loan_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        nullable=False
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False
    )
    loan_type: Mapped[str] = mapped_column(String(30), nullable=False)
    principal_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    current_balance: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="APPLIED", nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("employees.employee_id", ondelete="SET NULL"),
        nullable=True
    )
    application_date: Mapped[datetime.date] = mapped_column(Date, default=datetime.date.today, nullable=False)

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="loans")
    account: Mapped["Account"] = relationship("Account", back_populates="loans")
    approved_by_staff: Mapped["Employee | None"] = relationship(
        "Employee", back_populates="approved_loans"
    )
