import uuid
from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from backend.app.models.account import Account
from backend.app.models.transaction import Transaction
from backend.app.schemas.account import (
    AccountCreate,
    AccountStatusUpdate,
    AccountDetailResponse,
    AccountHolderInfo,
)
from backend.app.repositories.account_repository import account_repo
from backend.app.repositories.customer_repository import customer_repo


class AccountService:
    """
    Business Logic Layer for Account Management.
    Enforces banking rules: KYC compliance, account number generation,
    balance sanity checks, and account lifecycle states.
    """

    def open_account(self, db: Session, *, account_in: AccountCreate) -> Account:
        # 1. Validate customer existence and status
        customer = customer_repo.get(db, account_in.customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with ID '{account_in.customer_id}' was not found.",
            )

        if customer.kyc_status == "REJECTED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot open an account for a customer whose KYC verification was REJECTED.",
            )

        # 2. Generate standard 12-digit account number
        account_number = account_repo.generate_unique_account_number(db)

        initial_balance = Decimal(str(account_in.initial_deposit))
        if initial_balance < Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Initial deposit cannot be negative.",
            )

        # 3. Create Account within transaction
        account = Account(
            account_number=account_number,
            account_type=account_in.account_type,
            balance=initial_balance,
            status="ACTIVE",
            currency=account_in.currency,
        )
        db.add(account)
        db.flush()

        # 4. Link Customer as Primary Holder (Associative M:N Table)
        account_repo.link_customer(
            db,
            account_id=account.account_id,
            customer_id=customer.customer_id,
            ownership_type="PRIMARY",
            is_primary=True,
        )

        # 5. If initial deposit provided, create opening ledger transaction
        if initial_balance > Decimal("0.00"):
            ref_num = f"DEP-INIT-{uuid.uuid4().hex[:12].upper()}"
            opening_tx = Transaction(
                account_id=account.account_id,
                transaction_type="DEPOSIT",
                amount=initial_balance,
                balance_after=initial_balance,
                reference_number=ref_num,
                description="Initial Account Opening Deposit",
            )
            db.add(opening_tx)

        db.commit()
        db.refresh(account)
        return account

    def get_account(self, db: Session, *, account_id: uuid.UUID) -> Account:
        account = account_repo.get(db, account_id)
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Account with ID '{account_id}' was not found.",
            )
        return account

    def get_account_detail(self, db: Session, *, account_id: uuid.UUID) -> AccountDetailResponse:
        account = account_repo.get_with_holders(db, account_id)
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Account with ID '{account_id}' was not found.",
            )

        holders_info = []
        for assoc in account.holder_associations:
            holders_info.append(
                AccountHolderInfo(
                    customer_id=assoc.customer.customer_id,
                    full_name=assoc.customer.full_name,
                    email=assoc.customer.email,
                    phone=assoc.customer.phone,
                    ownership_type=assoc.ownership_type,
                    is_primary=assoc.is_primary,
                )
            )

        return AccountDetailResponse(
            account_id=account.account_id,
            account_number=account.account_number,
            account_type=account.account_type,
            balance=account.balance,
            status=account.status,
            currency=account.currency,
            created_at=account.created_at,
            updated_at=account.updated_at,
            holders=holders_info,
        )

    def update_account_status(
        self, db: Session, *, account_id: uuid.UUID, status_in: AccountStatusUpdate
    ) -> Account:
        account = self.get_account(db, account_id=account_id)

        # Business Rule: Cannot close account if funds remain
        if status_in.status == "CLOSED" and account.balance > Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot close account with positive balance ({account.currency} {account.balance}). Withdraw all funds first.",
            )

        account.status = status_in.status
        db.commit()
        db.refresh(account)
        return account


account_service = AccountService()
