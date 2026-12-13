import uuid
import math
from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams
from backend.app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
)
from backend.app.schemas.account import AccountResponse
from backend.app.schemas.common import PaginatedResponse, MessageResponse
from backend.app.services.customer_service import customer_service
from backend.app.repositories.customer_repository import customer_repo
from backend.app.repositories.account_repository import account_repo

router = APIRouter()


@router.post("/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def register_customer(
    customer_in: CustomerCreate,
    db: Session = Depends(get_db),
):
    """
    Register a new banking customer with strict KYC validation:
    - Enforces age threshold (>= 18 years)
    - Validates uniqueness of Email and Phone
    - Resolves and auto-creates postal code locality
    """
    return customer_service.register_customer(db, customer_in=customer_in)


@router.get("/", response_model=PaginatedResponse[CustomerResponse])
def list_customers(
    q: str | None = Query(None, description="Search by name, email, phone, or PIN code"),
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """Search and paginate through banking customers."""
    total = customer_repo.count_search(db, query=q)
    customers = customer_repo.search_customers(
        db, query=q, skip=pagination.skip, limit=pagination.limit
    )
    pages = math.ceil(total / pagination.size) if total > 0 else 1

    return PaginatedResponse[CustomerResponse](
        items=[CustomerResponse.model_validate(c) for c in customers],
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages,
    )


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Retrieve full profile of a single customer by ID."""
    return customer_service.get_customer(db, customer_id=customer_id)


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: uuid.UUID,
    customer_in: CustomerUpdate,
    db: Session = Depends(get_db),
):
    """Update customer contact info or KYC status."""
    return customer_service.update_customer(
        db, customer_id=customer_id, customer_in=customer_in
    )


@router.delete("/{customer_id}", response_model=MessageResponse)
def delete_customer(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """
    Delete a customer profile.
    Guarded: rejected if customer has active bank accounts or loan records.
    """
    customer_service.delete_customer(db, customer_id=customer_id)
    return MessageResponse(
        message=f"Customer '{customer_id}' successfully removed from system."
    )


@router.get("/{customer_id}/accounts", response_model=List[AccountResponse])
def list_customer_accounts(
    customer_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """List all bank accounts associated with a customer."""
    # Ensure customer exists
    customer_service.get_customer(db, customer_id=customer_id)
    accounts = account_repo.get_by_customer_id(db, customer_id)
    return [AccountResponse.model_validate(a) for a in accounts]
