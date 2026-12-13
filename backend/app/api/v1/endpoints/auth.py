from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db, get_current_active_staff
from backend.app.models.employee import Employee
from backend.app.schemas.auth import (
    StaffRegisterRequest,
    LoginRequest,
    TokenResponse,
    StaffResponse,
)
from backend.app.services.auth_service import auth_service

router = APIRouter()


@router.post("/register-staff", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
def register_bank_staff(
    req: StaffRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Register internal bank staff:
    - Hashes password with bcrypt
    - Assigns RBAC role (ADMIN, MANAGER, TELLER, AUDITOR)
    - Records audit log entry
    """
    client_ip = request.client.host if request.client else None
    return auth_service.register_staff(db, req=req, ip_address=client_ip)


@router.post("/login", response_model=TokenResponse)
def login(
    login_in: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Authenticate staff credentials and issue a signed Bearer JWT token.
    """
    client_ip = request.client.host if request.client else None
    return auth_service.authenticate_staff(db, login_in=login_in, ip_address=client_ip)


@router.get("/me", response_model=StaffResponse)
def get_current_user_profile(
    current_staff: Employee = Depends(get_current_active_staff),
):
    """Retrieve identity and permissions of the currently authenticated staff token."""
    return StaffResponse.model_validate(current_staff)
