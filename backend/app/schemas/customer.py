import uuid
import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from backend.app.schemas.postal_code import PostalCodeResponse


class CustomerBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150, description="Customer legal full name")
    email: EmailStr = Field(..., description="Unique customer email address")
    phone: str = Field(..., min_length=10, max_length=20, description="Unique primary phone number")
    street_address: str = Field(..., min_length=5, max_length=255, description="Residential street address")
    postal_code: str = Field(..., min_length=3, max_length=10, description="Locality PIN/Postal code")
    date_of_birth: datetime.date = Field(..., description="Customer date of birth (must be >= 18 years)")


class CustomerCreate(CustomerBase):
    city: str | None = Field(None, max_length=100, description="City (auto-creates postal code if new)")
    state: str | None = Field(None, max_length=100, description="State (auto-creates postal code if new)")


class CustomerUpdate(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(None, min_length=10, max_length=20)
    street_address: str | None = Field(None, min_length=5, max_length=255)
    postal_code: str | None = Field(None, min_length=3, max_length=10)
    kyc_status: str | None = Field(None, pattern="^(PENDING|VERIFIED|REJECTED)$")


class CustomerResponse(CustomerBase):
    customer_id: uuid.UUID
    kyc_status: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    locality: PostalCodeResponse | None = None

    model_config = ConfigDict(from_attributes=True)
