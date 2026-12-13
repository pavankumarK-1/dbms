import uuid
from typing import Generator, List
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import jwt

from backend.app.core.config import settings
from backend.app.core.security import decode_access_token
from backend.app.db.session import SessionLocal
from backend.app.models.employee import Employee
from backend.app.repositories.employee_repository import employee_repo

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login",
    auto_error=True,
)


def get_db() -> Generator[Session, None, None]:
    """Provides a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class PaginationParams:
    """Standardized pagination query parameters."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="Page number (1-indexed)"),
        size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    ):
        self.page = page
        self.size = size
        self.skip = (page - 1) * size
        self.limit = size


def get_current_active_staff(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Employee:
    """
    Authenticates the Bearer JWT token, validates signature/expiration,
    and returns the active Employee entity.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        employee_id_str: str = payload.get("sub")
        if not employee_id_str:
            raise credentials_exception
        employee_id = uuid.UUID(employee_id_str)
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    staff = employee_repo.get(db, employee_id)
    if not staff:
        raise credentials_exception

    if not staff.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff account is deactivated.",
        )

    return staff


class RequireRole:
    """
    Role-Based Access Control (RBAC) Dependency Gatekeeper.
    Usage: Depends(RequireRole(["ADMIN", "MANAGER"]))
    """

    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(
        self, current_staff: Employee = Depends(get_current_active_staff)
    ) -> Employee:
        if current_staff.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: requires one of {self.allowed_roles}. Current role: '{current_staff.role}'.",
            )
        return current_staff
