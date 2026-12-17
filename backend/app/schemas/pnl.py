from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import Money


class PositionPnL(BaseModel):
    symbol: str
    quantity: Decimal = Field(description="Quantity currently held")
    avg_cost: Decimal = Field(description="Average cost per unit of the current holding")
    current_price: Decimal | None = Field(
        description="Latest price from the prices collection; null if none has been set",
    )
    realized_pnl: Money
    unrealized_pnl: Money
    total_pnl: Money


class PnLSummary(BaseModel):
    method: str = Field(default="average_cost", description="Cost basis method")
    realized_pnl: Money
    unrealized_pnl: Money
    total_pnl: Money
    positions: list[PositionPnL]
