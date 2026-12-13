import uuid
import datetime
from decimal import Decimal
from typing import Literal, List
from pydantic import BaseModel, Field, ConfigDict


class AccountBase(BaseModel):
    account_type: Literal["SAVINGS", "CHECKING", "LOAN"] = Field(
        ..., description="Bank account product type"
    )
    currency: str = Field("INR", max_length=3, description="Currency ISO code")


class AccountCreate(AccountBase):
    customer_id: uuid.UUID = Field(..., description="Primary owner customer ID")
    initial_deposit: Decimal = Field(
        Decimal("0.00"), ge=0, description="Initial opening balance (>= 0)"
    )


class AccountStatusUpdate(BaseModel):
    status: Literal["ACTIVE", "DORMANT", "FROZEN", "CLOSED"] = Field(
        ..., description="Target operational status"
    )


class AccountHolderInfo(BaseModel):
    customer_id: uuid.UUID
    full_name: str
    email: str
    phone: str
    ownership_type: str
    is_primary: bool

    model_config = ConfigDict(from_attributes=True)


class AccountResponse(AccountBase):
    account_id: uuid.UUID
    account_number: str
    balance: Decimal
    status: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class AccountDetailResponse(AccountResponse):
    holders: List[AccountHolderInfo] = []

    model_config = ConfigDict(from_attributes=True)
