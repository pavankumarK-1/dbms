import uuid
import math
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams
from backend.app.schemas.loan import (
    LoanApplicationCreate,
    LoanStatusUpdate,
    LoanResponse,
)
from backend.app.schemas.common import PaginatedResponse
from backend.app.services.loan_service import loan_service
from backend.app.repositories.loan_repository import loan_repo

router = APIRouter()


@router.post("/", response_model=LoanResponse, status_code=status.HTTP_201_CREATED)
def apply_for_loan(
    loan_in: LoanApplicationCreate,
    db: Session = Depends(get_db),
):
    """
    Apply for a new bank loan:
    - Calculates interest based on product type
    - Generates unique loan number
    - Returns estimated monthly EMI installment
    """
    return loan_service.apply_for_loan(db, loan_in=loan_in)


@router.get("/", response_model=PaginatedResponse[LoanResponse])
def list_loans(
    customer_id: uuid.UUID | None = Query(None, description="Filter by applicant"),
    status: str | None = Query(None, description="APPLIED, APPROVED, REJECTED, DISBURSED, CLOSED"),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """List and paginate loan applications."""
    total = loan_repo.count_loans(db, customer_id=customer_id, status=status)
    loans = loan_repo.filter_loans(
        db,
        customer_id=customer_id,
        status=status,
        skip=pagination.skip,
        limit=pagination.limit,
    )
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    loan_items = []
    for l in loans:
        resp = LoanResponse.model_validate(l)
        resp.monthly_installment_estimate = loan_service.calculate_emi(
            l.principal_amount, l.interest_rate, l.term_months
        )
        loan_items.append(resp)

    return PaginatedResponse[LoanResponse](
        items=loan_items,
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )


@router.get("/{loan_id}", response_model=LoanResponse)
def get_loan(
    loan_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Retrieve full details of a specific loan."""
    loan = loan_repo.get(db, loan_id)
    if not loan:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Loan not found")
    resp = LoanResponse.model_validate(loan)
    resp.monthly_installment_estimate = loan_service.calculate_emi(
        loan.principal_amount, loan.interest_rate, loan.term_months
    )
    return resp


@router.patch("/{loan_id}/evaluate", response_model=LoanResponse)
def evaluate_loan(
    loan_id: uuid.UUID,
    update_in: LoanStatusUpdate,
    db: Session = Depends(get_db),
):
    """
    Underwrite/Evaluate loan application:
    - APPROVED / REJECTED / DISBURSED / CLOSED
    - If DISBURSED: automatically credits customer's linked account and appends ledger record.
    """
    return loan_service.evaluate_loan(db, loan_id=loan_id, update_in=update_in)
