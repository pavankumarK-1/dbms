import uuid
from typing import Sequence
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session, joinedload
from backend.app.models.customer import Customer
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate
from backend.app.repositories.base import BaseRepository


class CustomerRepository(BaseRepository[Customer, CustomerCreate, CustomerUpdate]):
    def get_with_locality(self, db: Session, customer_id: uuid.UUID) -> Customer | None:
        stmt = (
            select(Customer)
            .options(joinedload(Customer.locality))
            .where(Customer.customer_id == customer_id)
        )
        return db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, db: Session, email: str) -> Customer | None:
        stmt = select(Customer).where(Customer.email == email)
        return db.execute(stmt).scalar_one_or_none()

    def get_by_phone(self, db: Session, phone: str) -> Customer | None:
        stmt = select(Customer).where(Customer.phone == phone)
        return db.execute(stmt).scalar_one_or_none()

    def search_customers(
        self, db: Session, *, query: str | None = None, skip: int = 0, limit: int = 50
    ) -> Sequence[Customer]:
        stmt = select(Customer).options(joinedload(Customer.locality))
        if query:
            search_pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Customer.full_name.ilike(search_pattern),
                    Customer.email.ilike(search_pattern),
                    Customer.phone.ilike(search_pattern),
                    Customer.postal_code.ilike(search_pattern),
                )
            )
        stmt = stmt.order_by(Customer.created_at.desc()).offset(skip).limit(limit)
        return db.execute(stmt).scalars().all()

    def count_search(self, db: Session, *, query: str | None = None) -> int:
        stmt = select(func.count()).select_from(Customer)
        if query:
            search_pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Customer.full_name.ilike(search_pattern),
                    Customer.email.ilike(search_pattern),
                    Customer.phone.ilike(search_pattern),
                    Customer.postal_code.ilike(search_pattern),
                )
            )
        return db.execute(stmt).scalar() or 0


customer_repo = CustomerRepository(Customer)
