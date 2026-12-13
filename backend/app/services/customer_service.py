import uuid
import datetime
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from backend.app.models.customer import Customer
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate
from backend.app.repositories.customer_repository import customer_repo
from backend.app.repositories.postal_code_repository import postal_code_repo


class CustomerService:
    """
    Business Logic Layer for Customer Management.
    Enforces banking rules: KYC verification, age threshold, uniqueness, and deletion guards.
    """

    def register_customer(self, db: Session, *, customer_in: CustomerCreate) -> Customer:
        # 1. Enforce minimum age requirement (18 years)
        today = datetime.date.today()
        age = (
            today.year
            - customer_in.date_of_birth.year
            - (
                (today.month, today.day)
                < (customer_in.date_of_birth.month, customer_in.date_of_birth.day)
            )
        )
        if age < 18:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer must be at least 18 years old to open an account. Current age: {age}",
            )

        # 2. Check email uniqueness
        if customer_repo.get_by_email(db, customer_in.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A customer with email '{customer_in.email}' is already registered.",
            )

        # 3. Check phone uniqueness
        if customer_repo.get_by_phone(db, customer_in.phone):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A customer with phone number '{customer_in.phone}' is already registered.",
            )

        # 4. Ensure postal code locality exists (BCNF preservation)
        postal_code_repo.ensure_exists(
            db,
            postal_code=customer_in.postal_code,
            city=customer_in.city or "Unknown",
            state=customer_in.state or "Unknown",
        )

        # 5. Persist customer
        customer_dict = customer_in.model_dump(exclude={"city", "state"})
        customer = customer_repo.create(db, obj_in=customer_dict)
        db.commit()
        db.refresh(customer)
        return customer

    def get_customer(self, db: Session, *, customer_id: uuid.UUID) -> Customer:
        customer = customer_repo.get_with_locality(db, customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer with ID '{customer_id}' was not found.",
            )
        return customer

    def update_customer(
        self, db: Session, *, customer_id: uuid.UUID, customer_in: CustomerUpdate
    ) -> Customer:
        customer = self.get_customer(db, customer_id=customer_id)

        # Verify email uniqueness if changed
        if customer_in.email and customer_in.email != customer.email:
            if customer_repo.get_by_email(db, customer_in.email):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Email '{customer_in.email}' is already taken by another customer.",
                )

        # Verify phone uniqueness if changed
        if customer_in.phone and customer_in.phone != customer.phone:
            if customer_repo.get_by_phone(db, customer_in.phone):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Phone '{customer_in.phone}' is already taken by another customer.",
                )

        # Ensure postal code exists if changed
        if customer_in.postal_code and customer_in.postal_code != customer.postal_code:
            postal_code_repo.ensure_exists(
                db, postal_code=customer_in.postal_code, city="Unknown", state="Unknown"
            )

        updated_customer = customer_repo.update(db, db_obj=customer, obj_in=customer_in)
        db.commit()
        db.refresh(updated_customer)
        return updated_customer

    def delete_customer(self, db: Session, *, customer_id: uuid.UUID) -> None:
        customer = self.get_customer(db, customer_id=customer_id)

        # Deletion guard: Cannot delete customer with linked accounts
        if customer.account_associations:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete customer with active linked bank accounts. Close accounts first.",
            )

        # Deletion guard: Cannot delete customer with loans
        if customer.loans:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete customer with registered loan applications or obligations.",
            )

        customer_repo.remove(db, id=customer_id)
        db.commit()


customer_service = CustomerService()
