import uuid
from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.models.loan import Loan
from backend.app.models.account import Account
from backend.app.schemas.loan import (
    LoanApplicationCreate,
    LoanStatusUpdate,
    LoanResponse,
)
from backend.app.repositories.loan_repository import loan_repo
from backend.app.repositories.customer_repository import customer_repo
from backend.app.repositories.account_repository import account_repo
from backend.app.repositories.transaction_repository import transaction_repo


class LoanService:
    """
    Loan Servicing & Underwriting Engine.
    Coordinates loan applications, interest rate tiering, EMI calculations,
    and automatic balance disbursement with double-entry ledger integration.
    """

    INTEREST_RATES = {
        "HOME": Decimal("8.50"),
        "AUTO": Decimal("9.25"),
        "PERSONAL": Decimal("12.50"),
        "EDUCATION": Decimal("7.75"),
        "BUSINESS": Decimal("11.00"),
    }

    @staticmethod
    def calculate_emi(principal: Decimal, annual_rate: Decimal, months: int) -> Decimal:
        """
        Calculates Equal Monthly Installment (EMI) using standard banking formula:
        EMI = [P x r x (1+r)^n] / [(1+r)^n - 1]
        """
        if months <= 0 or principal <= 0:
            return Decimal("0.00")
        monthly_rate = (annual_rate / Decimal("100")) / Decimal("12")
        if monthly_rate == Decimal("0.00"):
            return (principal / Decimal(months)).quantize(Decimal("0.01"))

        # (1 + r)^n
        compounded = (Decimal("1.0") + monthly_rate) ** months
        emi = principal * monthly_rate * compounded / (compounded - Decimal("1.0"))
        return emi.quantize(Decimal("0.01"))

    def apply_for_loan(self, db: Session, *, loan_in: LoanApplicationCreate) -> LoanResponse:
        # 1. Validate customer
        customer = customer_repo.get(db, loan_in.customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Customer '{loan_in.customer_id}' was not found.",
            )

        if customer.kyc_status == "REJECTED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customer KYC is REJECTED. Cannot underwrite loan applications.",
            )

        # 2. Validate linked account
        account = account_repo.get(db, loan_in.account_id)
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Disbursement account '{loan_in.account_id}' was not found.",
            )

        if account.status != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Disbursement account is in '{account.status}' status. Must be ACTIVE.",
            )

        # 3. Determine Interest Rate & Generate Loan Number
        interest_rate = self.INTEREST_RATES.get(loan_in.loan_type, Decimal("10.00"))
        loan_number = loan_repo.generate_unique_loan_number(db)
        principal = Decimal(str(loan_in.principal_amount))

        loan = Loan(
            loan_number=loan_number,
            customer_id=loan_in.customer_id,
            account_id=loan_in.account_id,
            loan_type=loan_in.loan_type,
            principal_amount=principal,
            current_balance=principal,
            interest_rate=interest_rate,
            term_months=loan_in.term_months,
            status="APPLIED",
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)

        emi_est = self.calculate_emi(principal, interest_rate, loan_in.term_months)
        resp = LoanResponse.model_validate(loan)
        resp.monthly_installment_estimate = emi_est
        return resp

    def evaluate_loan(
        self, db: Session, *, loan_id: uuid.UUID, update_in: LoanStatusUpdate
    ) -> LoanResponse:
        loan = loan_repo.get(db, loan_id)
        if not loan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Loan '{loan_id}' was not found.",
            )

        target_status = update_in.status

        # If disbursement requested: credit account balance & write ledger entry
        if target_status == "DISBURSED":
            if loan.status not in ["APPLIED", "APPROVED"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot disburse loan in status '{loan.status}'.",
                )

            # Lock disbursement account
            stmt = select(Account).where(Account.account_id == loan.account_id).with_for_update()
            account = db.execute(stmt).scalar_one_or_none()
            if not account or account.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Linked disbursement account is not active.",
                )

            # Credit loan funds into customer account
            account.balance += loan.principal_amount
            ref_num = f"DISB-{uuid.uuid4().hex[:12].upper()}"

            transaction_repo.record_entry(
                db,
                account_id=account.account_id,
                transaction_type="DEPOSIT",
                amount=loan.principal_amount,
                balance_after=account.balance,
                reference_number=ref_num,
                description=f"Loan Disbursement: {loan.loan_type} Loan ({loan.loan_number})",
            )

            loan.status = "DISBURSED"
            loan.current_balance = loan.principal_amount
        else:
            loan.status = target_status

        if update_in.approved_by:
            loan.approved_by = update_in.approved_by

        db.commit()
        db.refresh(loan)

        emi_est = self.calculate_emi(loan.principal_amount, loan.interest_rate, loan.term_months)
        resp = LoanResponse.model_validate(loan)
        resp.monthly_installment_estimate = emi_est
        return resp


loan_service = LoanService()
