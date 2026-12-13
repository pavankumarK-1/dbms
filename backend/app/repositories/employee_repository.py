from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.employee import Employee
from backend.app.schemas.auth import StaffRegisterRequest
from backend.app.repositories.base import BaseRepository


class EmployeeRepository(BaseRepository[Employee, StaffRegisterRequest, dict]):
    def get_by_username(self, db: Session, username: str) -> Employee | None:
        stmt = select(Employee).where(Employee.username == username)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, db: Session, email: str) -> Employee | None:
        stmt = select(Employee).where(Employee.email == email)
        return db.execute(stmt).scalar_one_or_none()

    def create_staff(
        self,
        db: Session,
        *,
        full_name: str,
        email: str,
        username: str,
        password_hash: str,
        role: str,
    ) -> Employee:
        staff = Employee(
            full_name=full_name,
            email=email,
            username=username,
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        db.add(staff)
        db.flush()
        return staff


employee_repo = EmployeeRepository(Employee)
