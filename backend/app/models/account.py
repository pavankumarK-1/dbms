import uuid
from decimal import Decimal
from sqlalchemy import String, Numeric, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base, TimestampMixin


class Account(Base, TimestampMixin):
    """
    Core Bank Account Entity.
    Stores financial balances and operational status.
    """
    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint(
            "account_type IN ('SAVINGS', 'CHECKING', 'LOAN')",
            name="chk_account_type"
        ),
        CheckConstraint(
            "balance >= 0.00",
            name="chk_account_balance_positive"
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'DORMANT', 'FROZEN', 'CLOSED')",
            name="chk_account_status"
        ),
        Index("idx_accounts_number", "account_number"),
        Index("idx_accounts_status", "status"),
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    account_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    account_type: Mapped[str] = mapped_column(String(20), nullable=False)
    balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)

    # Relationships
    holder_associations: Mapped[list["AccountHolder"]] = relationship(
        "AccountHolder", back_populates="account", cascade="all, delete-orphan"
    )
    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="account"
    )
    outgoing_transfers: Mapped[list["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.source_account_id",
        back_populates="source_account"
    )
    incoming_transfers: Mapped[list["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.destination_account_id",
        back_populates="destination_account"
    )
    loans: Mapped[list["Loan"]] = relationship("Loan", back_populates="account")
