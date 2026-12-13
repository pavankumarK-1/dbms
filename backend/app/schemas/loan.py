import uuid
import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class LoanApplicationCreate(BaseModel):
    customer_id: uuid.UUID = Field(..., description="Borrower customer ID")
    account_id: uuid.UUID = Field(..., description="Linked disbursement/servicing account ID")
    loan_type: Literal["HOME", "PERSONAL", "AUTO", "EDUCATION", "BUSINESS"] = Field(
        ..., description="Loan product category"
    )
    principal_amount: Decimal = Field(..., gt=0, description="Requested principal amount")
    term_months: int = Field(..., gt=0, le=360, description="Repayment tenure in months")


class LoanStatusUpdate(BaseModel):
    status: Literal["APPROVED", "REJECTED", "DISBURSED", "CLOSED"] = Field(
        ..., description="Target loan status"
    )
    approved_by: uuid.UUID | None = Field(
        None, description="Employee ID performing review/approval"
    )


class LoanResponse(BaseModel):
    loan_id: uuid.UUID
    loan_number: str
    customer_id: uuid.UUID
    account_id: uuid.UUID
    loan_type: str
    principal_amount: Decimal
    current_balance: Decimal
    interest_rate: Decimal
    term_months: int
    status: str
    approved_by: uuid.UUID | None = None
    application_date: datetime.date
    monthly_installment_estimate: Decimal | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
