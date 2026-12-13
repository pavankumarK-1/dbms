import uuid
import math
from decimal import Decimal
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams
from backend.app.schemas.account import (
    AccountCreate,
    AccountStatusUpdate,
    AccountResponse,
    AccountDetailResponse,
)
from backend.app.schemas.common import PaginatedResponse
from backend.app.services.account_service import account_service
from backend.app.repositories.account_repository import account_repo

router = APIRouter()


class BalanceCheckResponse(BaseModel):
    account_id: uuid.UUID
    account_number: str
    balance: Decimal
    currency: str
    status: str


@router.post("/", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def open_account(
    account_in: AccountCreate,
    db: Session = Depends(get_db),
):
    """
    Open a new bank account for an existing customer:
    - Verifies customer KYC status
    - Generates 12-digit ISO account number
    - Links customer in AccountHolder (M:N)
    - Automatically records opening deposit in ledger if initial deposit > 0
    """
    return account_service.open_account(db, account_in=account_in)


@router.get("/", response_model=PaginatedResponse[AccountResponse])
def list_accounts(
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """List and paginate all bank accounts."""
    total = account_repo.count(db)
    accounts = account_repo.get_multi(db, skip=pagination.skip, limit=pagination.limit)
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    return PaginatedResponse[AccountResponse](
        items=[AccountResponse.model_validate(a) for a in accounts],
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )


@router.get("/{account_id}", response_model=AccountDetailResponse)
def get_account_details(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Retrieve full account details including constituent account holders."""
    return account_service.get_account_detail(db, account_id=account_id)


@router.get("/{account_id}/balance", response_model=BalanceCheckResponse)
def check_balance(
    account_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Check current cleared balance of an account."""
    account = account_service.get_account(db, account_id=account_id)
    return BalanceCheckResponse(
        account_id=account.account_id,
        account_number=account.account_number,
        balance=account.balance,
        currency=account.currency,
        status=account.status,
    )


@router.patch("/{account_id}/status", response_model=AccountResponse)
def update_account_status(
    account_id: uuid.UUID,
    status_in: AccountStatusUpdate,
    db: Session = Depends(get_db),
):
    """
    Update operational status (ACTIVE, DORMANT, FROZEN, CLOSED).
    Guarded: cannot close an account if remaining positive balance exists.
    """
    return account_service.update_account_status(
        db, account_id=account_id, status_in=status_in
    )
