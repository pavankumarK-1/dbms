import uuid
import datetime
from decimal import Decimal
from sqlalchemy import String, Numeric, DateTime, ForeignKey, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class Transfer(Base):
    """
    Fund Transfer Intent & State Entity.
    Coordinates double-entry transactions and enforces request idempotency.
    """
    __tablename__ = "transfers"
    __table_args__ = (
        CheckConstraint(
            "amount > 0.00",
            name="chk_transfer_amount_positive"
        ),
        CheckConstraint(
            "status IN ('INITIATED', 'COMPLETED', 'FAILED', 'REVERSED')",
            name="chk_transfer_status"
        ),
        CheckConstraint(
            "source_account_id <> destination_account_id",
            name="chk_transfer_different_accounts"
        ),
        Index("idx_transfers_source", "source_account_id"),
        Index("idx_transfers_dest", "destination_account_id"),
        Index("idx_transfers_ref", "reference_number"),
        Index("idx_transfers_idempotency", "idempotency_key"),
    )

    transfer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    source_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False
    )
    destination_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.account_id", ondelete="RESTRICT"),
        nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="INITIATED", nullable=False)
    reference_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    source_account: Mapped["Account"] = relationship(
        "Account", foreign_keys=[source_account_id], back_populates="outgoing_transfers"
    )
    destination_account: Mapped["Account"] = relationship(
        "Account", foreign_keys=[destination_account_id], back_populates="incoming_transfers"
    )
    ledger_entries: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="transfer"
    )
