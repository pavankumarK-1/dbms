import uuid
import datetime
from decimal import Decimal
from typing import Sequence
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import TransactionResponse
from backend.app.repositories.base import BaseRepository


class TransactionRepository(BaseRepository[Transaction, dict, dict]):
    def record_entry(
        self,
        db: Session,
        *,
        account_id: uuid.UUID,
        transaction_type: str,
        amount: Decimal,
        balance_after: Decimal,
        reference_number: str,
        description: str,
        transfer_id: uuid.UUID | None = None,
    ) -> Transaction:
        entry = Transaction(
            account_id=account_id,
            transfer_id=transfer_id,
            transaction_type=transaction_type,
            amount=amount,
            balance_after=balance_after,
            reference_number=reference_number,
            description=description,
        )
        db.add(entry)
        db.flush()
        return entry

    def filter_transactions(
        self,
        db: Session,
        *,
        account_id: uuid.UUID | None = None,
        transaction_type: str | None = None,
        start_date: datetime.datetime | None = None,
        end_date: datetime.datetime | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Transaction]:
        stmt = select(Transaction)
        conditions = []

        if account_id:
            conditions.append(Transaction.account_id == account_id)
        if transaction_type:
            conditions.append(Transaction.transaction_type == transaction_type)
        if start_date:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date:
            conditions.append(Transaction.transaction_date <= end_date)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        stmt = stmt.order_by(Transaction.transaction_date.desc()).offset(skip).limit(limit)
        return db.execute(stmt).scalars().all()

    def count_transactions(
        self,
        db: Session,
        *,
        account_id: uuid.UUID | None = None,
        transaction_type: str | None = None,
        start_date: datetime.datetime | None = None,
        end_date: datetime.datetime | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(Transaction)
        conditions = []

        if account_id:
            conditions.append(Transaction.account_id == account_id)
        if transaction_type:
            conditions.append(Transaction.transaction_type == transaction_type)
        if start_date:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date:
            conditions.append(Transaction.transaction_date <= end_date)

        if conditions:
            stmt = stmt.where(and_(*conditions))

        return db.execute(stmt).scalar() or 0

    def get_recent(self, db: Session, limit: int = 10) -> Sequence[Transaction]:
        stmt = (
            select(Transaction)
            .order_by(Transaction.transaction_date.desc())
            .limit(limit)
        )
        return db.execute(stmt).scalars().all()

    def get_sum_by_types(self, db: Session, types: list[str]) -> Decimal:
        stmt = (
            select(func.coalesce(func.sum(Transaction.amount), Decimal("0.00")))
            .where(Transaction.transaction_type.in_(types))
        )
        return db.execute(stmt).scalar() or Decimal("0.00")


transaction_repo = TransactionRepository(Transaction)
