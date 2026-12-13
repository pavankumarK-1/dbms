import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import DateTime, func


class Base(DeclarativeBase):
    """
    SQLAlchemy 2.x Declarative Base class.
    All database models inherit from this base class.
    """
    pass


class TimestampMixin:
    """
    Reusable mixin providing created_at and updated_at audit timestamps
    with UTC timezone awareness.
    """
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
