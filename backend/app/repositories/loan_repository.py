import uuid
import random
import datetime
from decimal import Decimal
from typing import Sequence
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from backend.app.models.loan import Loan
from backend.app.repositories.base import BaseRepository


class LoanRepository(BaseRepository[Loan, dict, dict]):
    def generate_unique_loan_number(self, db: Session) -> str:
        current_year = datetime.date.today().year
        while True:
            candidate = f"LN{current_year}{random.randint(100000, 999999)}"
            stmt = select(func.count()).select_from(Loan).where(Loan.loan_number == candidate)
            exists = db.execute(stmt).scalar()
            if not exists:
                return candidate

    def filter_loans(
        self,
        db: Session,
        *,
        customer_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Sequence[Loan]:
        stmt = select(Loan)
        conditions = []
        if customer_id:
            conditions.append(Loan.customer_id == customer_id)
        if status:
            conditions.append(Loan.status == status)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        stmt = stmt.order_by(Loan.created_at.desc()).offset(skip).limit(limit)
        return db.execute(stmt).scalars().all()

    def count_loans(
        self,
        db: Session,
        *,
        customer_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(Loan)
        conditions = []
        if customer_id:
            conditions.append(Loan.customer_id == customer_id)
        if status:
            conditions.append(Loan.status == status)
        if conditions:
            stmt = stmt.where(and_(*conditions))

        return db.execute(stmt).scalar() or 0

    def get_portfolio_summary(self, db: Session) -> tuple[int, Decimal]:
        """Returns (active_loans_count, total_disbursed_portfolio_value)"""
        stmt = (
            select(
                func.count(Loan.loan_id),
                func.coalesce(func.sum(Loan.current_balance), Decimal("0.00")),
            )
            .where(Loan.status.in_(["APPROVED", "DISBURSED"]))
        )
        row = db.execute(stmt).fetchone()
        if row:
            return int(row[0]), Decimal(str(row[1]))
        return 0, Decimal("0.00")


loan_repo = LoanRepository(Loan)
