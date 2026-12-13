import uuid
import datetime
from decimal import Decimal
from sqlalchemy import String, Numeric, DateTime, ForeignKey, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class Transaction(Base):
    """
    Immutable Financial Ledger Entry.
    Every credit or debit event affecting an account balance is permanently recorded here.
    """
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('DEPOSIT', 'WITHDRAWAL', 'TRANSFER_DEBIT', 'TRANSFER_CREDIT')",
            name="chk_transaction_type"
        ),
        CheckConstraint(
            "amount > 0.00",
            name="chk_transaction_amount_positive"
        ),
        CheckConstraint(
            "balance_after >= 0.00",
            name="chk_transaction_balance_after"
        ),
        Index("idx_transactions_account_date", "account_id", "transaction_date"),
        Index("idx_transactions_type", "transaction_type"),
        Index("idx_transactions_transfer", "transfer_id"),
        Index("idx_transactions_ref", "reference_number"),
    )

    transaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False
    )
    transfer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transfers.transfer_id", ondelete="SET NULL"),
        nullable=True
    )
    transaction_type: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    reference_number: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    transaction_date: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    account: Mapped["Account"] = relationship("Account", back_populates="transactions")
    transfer: Mapped["Transfer | None"] = relationship("Transfer", back_populates="ledger_entries")
