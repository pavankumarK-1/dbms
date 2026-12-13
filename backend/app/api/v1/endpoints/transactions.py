import uuid
import datetime
import math
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams
from backend.app.schemas.transaction import (
    DepositRequest,
    WithdrawRequest,
    TransferRequest,
    TransactionResponse,
    TransferResponse,
)
from backend.app.schemas.common import PaginatedResponse
from backend.app.services.transaction_service import transaction_service
from backend.app.repositories.transaction_repository import transaction_repo

router = APIRouter()


@router.post("/deposit", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def deposit_funds(
    deposit_in: DepositRequest,
    db: Session = Depends(get_db),
):
    """
    Deposit funds into an account:
    - Pessimistic row locking (SELECT ... FOR UPDATE)
    - Updates cleared balance
    - Appends immutable DEPOSIT ledger entry
    """
    return transaction_service.deposit(db, deposit_in=deposit_in)


@router.post("/withdraw", response_model=TransactionResponse, status_code=status.HTTP_200_OK)
def withdraw_funds(
    withdraw_in: WithdrawRequest,
    db: Session = Depends(get_db),
):
    """
    Withdraw funds from an account:
    - Pessimistic row locking (SELECT ... FOR UPDATE)
    - Balance sufficiency verification
    - Updates cleared balance
    - Appends immutable WITHDRAWAL ledger entry
    """
    return transaction_service.withdraw(db, withdraw_in=withdraw_in)


@router.post("/transfer", response_model=TransferResponse, status_code=status.HTTP_200_OK)
def transfer_funds(
    transfer_in: TransferRequest,
    db: Session = Depends(get_db),
):
    """
    Execute an atomic Inter-Account Fund Transfer:
    - Enforces request idempotency via idempotency_key
    - Deadlock-free ordered row locks (min_uuid -> max_uuid)
    - Debits source account (TRANSFER_DEBIT)
    - Credits destination account (TRANSFER_CREDIT)
    - Double-entry ledger audit records
    - Single atomic commit or complete rollback
    """
    return transaction_service.transfer(db, transfer_in=transfer_in)


@router.get("/", response_model=PaginatedResponse[TransactionResponse])
def get_transaction_history(
    account_id: uuid.UUID | None = Query(None, description="Filter by account ID"),
    transaction_type: str | None = Query(None, description="DEPOSIT, WITHDRAWAL, TRANSFER_DEBIT, TRANSFER_CREDIT"),
    start_date: datetime.datetime | None = Query(None, description="Earliest date"),
    end_date: datetime.datetime | None = Query(None, description="Latest date"),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """Retrieve and filter historical ledger transactions."""
    total = transaction_repo.count_transactions(
        db,
        account_id=account_id,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date,
    )
    items = transaction_repo.filter_transactions(
        db,
        account_id=account_id,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date,
        skip=pagination.skip,
        limit=pagination.limit,
    )
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    return PaginatedResponse[TransactionResponse](
        items=[TransactionResponse.model_validate(t) for t in items],
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )
