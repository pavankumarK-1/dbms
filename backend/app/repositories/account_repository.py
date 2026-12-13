import uuid
import random
from typing import Sequence
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload
from backend.app.models.account import Account
from backend.app.models.account_holder import AccountHolder
from backend.app.schemas.account import AccountCreate, AccountStatusUpdate
from backend.app.repositories.base import BaseRepository


class AccountRepository(BaseRepository[Account, AccountCreate, AccountStatusUpdate]):
    def get_by_account_number(self, db: Session, account_number: str) -> Account | None:
        stmt = select(Account).where(Account.account_number == account_number)
        return db.execute(stmt).scalar_one_or_none()

    def get_with_holders(self, db: Session, account_id: uuid.UUID) -> Account | None:
        stmt = (
            select(Account)
            .options(
                joinedload(Account.holder_associations).joinedload(AccountHolder.customer)
            )
            .where(Account.account_id == account_id)
        )
        return db.execute(stmt).unique().scalar_one_or_none()

    def get_by_customer_id(self, db: Session, customer_id: uuid.UUID) -> Sequence[Account]:
        stmt = (
            select(Account)
            .join(AccountHolder, Account.account_id == AccountHolder.account_id)
            .where(AccountHolder.customer_id == customer_id)
            .order_by(Account.created_at.desc())
        )
        return db.execute(stmt).scalars().all()

    def generate_unique_account_number(self, db: Session) -> str:
        """
        Generates a 12-digit standard ISO-compliant banking account number:
        Format: 1001 (Branch code) + 8 pseudo-random unique digits.
        """
        while True:
            candidate = f"1001{random.randint(10000000, 99999999)}"
            stmt = select(func.count()).select_from(Account).where(Account.account_number == candidate)
            exists = db.execute(stmt).scalar()
            if not exists:
                return candidate

    def link_customer(
        self,
        db: Session,
        *,
        account_id: uuid.UUID,
        customer_id: uuid.UUID,
        ownership_type: str = "PRIMARY",
        is_primary: bool = True
    ) -> AccountHolder:
        holder = AccountHolder(
            account_id=account_id,
            customer_id=customer_id,
            ownership_type=ownership_type,
            is_primary=is_primary,
        )
        db.add(holder)
        db.flush()
        return holder


account_repo = AccountRepository(Account)
