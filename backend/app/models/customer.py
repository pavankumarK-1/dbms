import uuid
import datetime
from sqlalchemy import String, Date, DateTime, ForeignKey, CheckConstraint, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base, TimestampMixin


class Customer(Base, TimestampMixin):
    """
    Verified Customer Entity.
    Stores personal KYC and contact information.
    """
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint(
            "kyc_status IN ('PENDING', 'VERIFIED', 'REJECTED')",
            name="chk_customer_kyc_status"
        ),
        CheckConstraint(
            "date_of_birth <= CURRENT_DATE - INTERVAL '18 years'",
            name="chk_customer_dob_18"
        ),
        Index("idx_customers_email", "email"),
        Index("idx_customers_phone", "phone"),
        Index("idx_customers_postal", "postal_code"),
    )

    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    street_address: Mapped[str] = mapped_column(String(255), nullable=False)
    postal_code: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("postal_codes.postal_code", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False
    )
    date_of_birth: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    kyc_status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)

    # Relationships
    locality: Mapped["PostalCode"] = relationship("PostalCode", back_populates="customers")
    account_associations: Mapped[list["AccountHolder"]] = relationship(
        "AccountHolder", back_populates="customer", cascade="all, delete-orphan"
    )
    loans: Mapped[list["Loan"]] = relationship("Loan", back_populates="customer")
