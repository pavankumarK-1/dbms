import uuid
import datetime
from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.account import Account
from backend.app.models.transfer import Transfer
from backend.app.models.transaction import Transaction
from backend.app.schemas.transaction import (
    DepositRequest,
    WithdrawRequest,
    TransferRequest,
    TransferResponse,
    TransactionResponse,
)
from backend.app.repositories.transfer_repository import transfer_repo
from backend.app.repositories.transaction_repository import transaction_repo
from backend.app.repositories.account_repository import account_repo


class TransactionService:
    """
    Core Banking Financial Processing Engine.
    Guarantees ACID transactions, pessimistic row-level locking (SELECT FOR UPDATE),
    deadlock-free deterministic ordering, and payment request idempotency.
    """

    def deposit(self, db: Session, *, deposit_in: DepositRequest) -> TransactionResponse:
        """
        Executes a cash/teller deposit inside an ACID transaction.
        Acquires an exclusive row lock on the target account.
        """
        amount = Decimal(str(deposit_in.amount))
        if amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Deposit amount must be strictly greater than zero.",
            )

        try:
            # Pessimistic row-level lock
            stmt = (
                select(Account)
                .where(Account.account_id == deposit_in.account_id)
                .with_for_update()
            )
            account = db.execute(stmt).scalar_one_or_none()

            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Account '{deposit_in.account_id}' was not found.",
                )

            if account.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot deposit to account in '{account.status}' status.",
                )

            # Update balance
            account.balance += amount
            ref_num = f"DEP-{uuid.uuid4().hex[:12].upper()}"

            # Immutable ledger entry
            tx = transaction_repo.record_entry(
                db,
                account_id=account.account_id,
                transaction_type="DEPOSIT",
                amount=amount,
                balance_after=account.balance,
                reference_number=ref_num,
                description=deposit_in.description,
            )

            db.commit()
            db.refresh(tx)
            return TransactionResponse.model_validate(tx)
        except Exception:
            db.rollback()
            raise

    def withdraw(self, db: Session, *, withdraw_in: WithdrawRequest) -> TransactionResponse:
        """
        Executes an ATM/teller withdrawal inside an ACID transaction.
        Acquires an exclusive row lock and enforces sufficient balance.
        """
        amount = Decimal(str(withdraw_in.amount))
        if amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Withdrawal amount must be strictly greater than zero.",
            )

        try:
            # Pessimistic row-level lock
            stmt = (
                select(Account)
                .where(Account.account_id == withdraw_in.account_id)
                .with_for_update()
            )
            account = db.execute(stmt).scalar_one_or_none()

            if not account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Account '{withdraw_in.account_id}' was not found.",
                )

            if account.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot withdraw from account in '{account.status}' status.",
                )

            if account.balance < amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient balance. Current: {account.currency} {account.balance}, Requested: {account.currency} {amount}.",
                )

            # Update balance
            account.balance -= amount
            ref_num = f"WTH-{uuid.uuid4().hex[:12].upper()}"

            # Immutable ledger entry
            tx = transaction_repo.record_entry(
                db,
                account_id=account.account_id,
                transaction_type="WITHDRAWAL",
                amount=amount,
                balance_after=account.balance,
                reference_number=ref_num,
                description=withdraw_in.description,
            )

            db.commit()
            db.refresh(tx)
            return TransactionResponse.model_validate(tx)
        except Exception:
            db.rollback()
            raise

    def transfer(self, db: Session, *, transfer_in: TransferRequest) -> TransferResponse:
        """
        Executes an atomic Double-Entry Inter-Account Fund Transfer.

        Key Safety Guarantees:
        1. IDEMPOTENCY: Deduplicates duplicate client submissions using idempotency_key.
        2. DEADLOCK PREVENTION: Orders row locks strictly by UUID string (min_id -> max_id)
           eliminating cyclic wait conditions between concurrent mutual transfers.
        3. ATOMICITY: Debits source, credits destination, and writes 2 ledger entries in 1 transaction.
        4. ISOLATION: Acquires exclusive row locks (FOR UPDATE) so concurrent reads cannot see stale balances.
        """
        # 1. Check Idempotency Key
        existing_transfer = transfer_repo.get_by_idempotency_key(
            db, transfer_in.idempotency_key
        )
        if existing_transfer:
            # If already processed, return existing record safely without double-charging
            if existing_transfer.status == "COMPLETED":
                return TransferResponse.model_validate(existing_transfer)
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Transfer with idempotency key was previously processed with status: {existing_transfer.status}. Reason: {existing_transfer.failure_reason}",
                )

        # 2. Validation
        if transfer_in.source_account_id == transfer_in.destination_account_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Source and destination accounts cannot be identical.",
            )

        amount = Decimal(str(transfer_in.amount))
        if amount <= Decimal("0.00"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Transfer amount must be strictly greater than zero.",
            )

        ref_number = f"TRF-{uuid.uuid4().hex[:12].upper()}"

        try:
            # 3. Deadlock Prevention: Deterministic Lock Acquisition Order
            # Sort account UUIDs to ensure all concurrent transactions lock accounts in identical order!
            account_ids = sorted(
                [transfer_in.source_account_id, transfer_in.destination_account_id]
            )
            first_id, second_id = account_ids[0], account_ids[1]

            # Lock first account
            stmt1 = select(Account).where(Account.account_id == first_id).with_for_update()
            acc1 = db.execute(stmt1).scalar_one_or_none()

            # Lock second account
            stmt2 = select(Account).where(Account.account_id == second_id).with_for_update()
            acc2 = db.execute(stmt2).scalar_one_or_none()

            if not acc1 or not acc2:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="One or both transfer accounts do not exist.",
                )

            # Map back to source and destination
            source = acc1 if acc1.account_id == transfer_in.source_account_id else acc2
            dest = acc2 if acc1.account_id == transfer_in.source_account_id else acc1

            # Check statuses
            if source.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Source account is not active (Status: {source.status}).",
                )
            if dest.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Destination account is not active (Status: {dest.status}).",
                )

            # Check sufficient balance
            if source.balance < amount:
                # Record failed transfer intent for auditability
                failed_trf = transfer_repo.create_transfer_intent(
                    db,
                    source_account_id=source.account_id,
                    destination_account_id=dest.account_id,
                    amount=amount,
                    reference_number=ref_number,
                    idempotency_key=transfer_in.idempotency_key,
                    status="FAILED",
                )
                failed_trf.failure_reason = "Insufficient funds in source account."
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient balance. Current: {source.currency} {source.balance}, Required: {source.currency} {amount}.",
                )

            # 4. Atomic Execution
            # Create completed transfer record
            transfer_record = transfer_repo.create_transfer_intent(
                db,
                source_account_id=source.account_id,
                destination_account_id=dest.account_id,
                amount=amount,
                reference_number=ref_number,
                idempotency_key=transfer_in.idempotency_key,
                status="COMPLETED",
            )
            transfer_record.completed_at = datetime.datetime.now(datetime.timezone.utc)

            # Debit Source Account
            source.balance -= amount
            debit_tx = transaction_repo.record_entry(
                db,
                account_id=source.account_id,
                transaction_type="TRANSFER_DEBIT",
                amount=amount,
                balance_after=source.balance,
                reference_number=f"{ref_number}-DR",
                description=f"Transfer to {dest.account_number}: {transfer_in.description}",
                transfer_id=transfer_record.transfer_id,
            )

            # Credit Destination Account
            dest.balance += amount
            credit_tx = transaction_repo.record_entry(
                db,
                account_id=dest.account_id,
                transaction_type="TRANSFER_CREDIT",
                amount=amount,
                balance_after=dest.balance,
                reference_number=f"{ref_number}-CR",
                description=f"Transfer from {source.account_number}: {transfer_in.description}",
                transfer_id=transfer_record.transfer_id,
            )

            # Single atomic commit for all operations
            db.commit()
            db.refresh(transfer_record)
            return TransferResponse.model_validate(transfer_record)
        except HTTPException:
            raise
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Transfer processing error: {str(e)}",
            )


transaction_service = TransactionService()
