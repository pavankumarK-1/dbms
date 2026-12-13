import uuid
import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class DepositRequest(BaseModel):
    account_id: uuid.UUID = Field(..., description="Target account ID to credit")
    amount: Decimal = Field(..., gt=0, description="Amount to deposit (> 0)")
    description: str = Field("Cash Deposit", max_length=255, description="Transaction narrative")


class WithdrawRequest(BaseModel):
    account_id: uuid.UUID = Field(..., description="Source account ID to debit")
    amount: Decimal = Field(..., gt=0, description="Amount to withdraw (> 0)")
    description: str = Field("Cash Withdrawal", max_length=255, description="Transaction narrative")


class TransferRequest(BaseModel):
    source_account_id: uuid.UUID = Field(..., description="Debit account ID")
    destination_account_id: uuid.UUID = Field(..., description="Credit account ID")
    amount: Decimal = Field(..., gt=0, description="Transfer amount (> 0)")
    description: str = Field("Fund Transfer", max_length=255, description="Transfer narrative")
    idempotency_key: str = Field(
        ..., min_length=16, max_length=128, description="Unique client idempotency token"
    )


class TransactionResponse(BaseModel):
    transaction_id: uuid.UUID
    account_id: uuid.UUID
    transfer_id: uuid.UUID | None = None
    transaction_type: str
    amount: Decimal
    balance_after: Decimal
    reference_number: str
    description: str
    transaction_date: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class TransferResponse(BaseModel):
    transfer_id: uuid.UUID
    source_account_id: uuid.UUID
    destination_account_id: uuid.UUID
    amount: Decimal
    status: str
    reference_number: str
    idempotency_key: str
    failure_reason: str | None = None
    created_at: datetime.datetime
    completed_at: datetime.datetime | None = None

    model_config = ConfigDict(from_attributes=True)
