import datetime
from pydantic import BaseModel, Field, ConfigDict


class PostalCodeBase(BaseModel):
    postal_code: str = Field(..., min_length=3, max_length=10, description="PIN or Postal code")
    city: str = Field(..., min_length=2, max_length=100, description="City / District name")
    state: str = Field(..., min_length=2, max_length=100, description="State / Province name")


class PostalCodeCreate(PostalCodeBase):
    pass


class PostalCodeResponse(PostalCodeBase):
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
