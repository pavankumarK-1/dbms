import uuid
import datetime
from sqlalchemy import String, Boolean, DateTime, ForeignKey, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class AccountHolder(Base):
    """
    Many-to-Many Associative Entity between Accounts and Customers.
    Supports single ownership, joint accounts, and beneficiary designations (BCNF).
    """
    __tablename__ = "account_holders"
    __table_args__ = (
        CheckConstraint(
            "ownership_type IN ('PRIMARY', 'JOINT', 'BENEFICIARY')",
            name="chk_ownership_type"
        ),
        Index("idx_account_holders_customer", "customer_id"),
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        primary_key=True
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.customer_id", ondelete="RESTRICT"),
        primary_key=True
    )
    ownership_type: Mapped[str] = mapped_column(String(20), default="PRIMARY", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    linked_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    account: Mapped["Account"] = relationship("Account", back_populates="holder_associations")
    customer: Mapped["Customer"] = relationship("Customer", back_populates="account_associations")
