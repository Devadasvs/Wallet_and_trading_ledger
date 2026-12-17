from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.transactions import Price


class PriceIn(BaseModel):
    price: Price = Field(examples=["192.35"])


class PriceOut(BaseModel):
    symbol: str
    price: Decimal
    updated_at: datetime
