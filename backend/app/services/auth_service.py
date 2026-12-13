from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from backend.app.models.employee import Employee
from backend.app.schemas.auth import (
    StaffRegisterRequest,
    LoginRequest,
    TokenResponse,
    StaffResponse,
)
from backend.app.repositories.employee_repository import employee_repo
from backend.app.repositories.audit_log_repository import audit_log_repo
from backend.app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
)


class AuthService:
    """
    Staff Authentication & Identity Lifecycle Service.
    Enforces password hashing (bcrypt), JWT generation, and login audit tracking.
    """

    def register_staff(
        self, db: Session, *, req: StaffRegisterRequest, ip_address: str | None = None
    ) -> StaffResponse:
        # 1. Uniqueness checks
        if employee_repo.get_by_username(db, req.username):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Username '{req.username}' is already in use.",
            )
        if employee_repo.get_by_email(db, req.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{req.email}' is already registered.",
            )

        # 2. Hash password with bcrypt
        pwd_hash = get_password_hash(req.password)

        # 3. Create employee entity
        staff = employee_repo.create_staff(
            db,
            full_name=req.full_name,
            email=req.email,
            username=req.username,
            password_hash=pwd_hash,
            role=req.role,
        )

        # 4. Audit Log
        audit_log_repo.log_event(
            db,
            employee_id=staff.employee_id,
            action="STAFF_REGISTERED",
            entity_type="EMPLOYEE",
            entity_id=str(staff.employee_id),
            new_values={"username": staff.username, "role": staff.role, "email": staff.email},
            ip_address=ip_address,
        )

        db.commit()
        db.refresh(staff)
        return StaffResponse.model_validate(staff)

    def authenticate_staff(
        self, db: Session, *, login_in: LoginRequest, ip_address: str | None = None
    ) -> TokenResponse:
        staff = employee_repo.get_by_username(db, login_in.username)
        if not staff or not verify_password(login_in.password, staff.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not staff.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff account is disabled. Contact system administrator.",
            )

        # Audit login
        audit_log_repo.log_event(
            db,
            employee_id=staff.employee_id,
            action="LOGIN_SUCCESS",
            entity_type="EMPLOYEE",
            entity_id=str(staff.employee_id),
            ip_address=ip_address,
        )
        db.commit()

        token = create_access_token(subject=staff.employee_id, role=staff.role)
        return TokenResponse(
            access_token=token,
            role=staff.role,
            username=staff.username,
            employee_id=staff.employee_id,
        )


auth_service = AuthService()
