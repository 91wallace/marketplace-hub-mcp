"""Normalized typed records."""
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: str
    id: str = Field(min_length=1)
    status: str = Field(pattern="^(paid|completed|cancelled|refunded|unpaid|unknown)$")
    date: date
    currency: str | None = None
    amount: str | None = None

    @field_validator("amount")
    @classmethod
    def check_amount(cls, value):
        if value is not None and (not Decimal(value).is_finite() or Decimal(value) < 0):
            raise ValueError("invalid amount")
        return value

class Inventory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: str
    sku: str = Field(min_length=1)
    warehouse: str | None = None
    quantity: int | None = Field(default=None, ge=0)

class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[dict]
    next_cursor: str | None
