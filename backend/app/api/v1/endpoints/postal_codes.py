from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, PaginationParams
from backend.app.schemas.postal_code import PostalCodeCreate, PostalCodeResponse
from backend.app.repositories.postal_code_repository import postal_code_repo

router = APIRouter()


@router.get("/", response_model=List[PostalCodeResponse])
def list_postal_codes(
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """Retrieve registered postal code localities."""
    return postal_code_repo.get_multi(db, skip=pagination.skip, limit=pagination.limit)


@router.post("/", response_model=PostalCodeResponse, status_code=status.HTTP_201_CREATED)
def create_postal_code(
    postal_in: PostalCodeCreate,
    db: Session = Depends(get_db),
):
    """Create a new postal code locality."""
    existing = postal_code_repo.get_by_code(db, postal_in.postal_code)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Postal code '{postal_in.postal_code}' already exists.",
        )
    created = postal_code_repo.create(db, obj_in=postal_in)
    db.commit()
    db.refresh(created)
    return created
