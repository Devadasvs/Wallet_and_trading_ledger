from typing import Annotated

from fastapi import APIRouter, Path

from app.deps import CurrentUser, Database
from app.schemas.common import error_responses
from app.schemas.prices import PriceIn, PriceOut
from app.services import prices as price_service

router = APIRouter(prefix="/prices", tags=["Prices"])


@router.put(
    "/{symbol}",
    response_model=PriceOut,
    summary="Set the current price of a symbol",
    description=(
        "Prices are stored locally (no external API). Creates the symbol if it "
        "doesn't exist yet. Unrealized P&L uses these prices."
    ),
    responses=error_responses(401),
)
async def set_price(
    symbol: Annotated[str, Path(pattern=r"^[A-Za-z0-9.\-]{1,10}$", examples=["AAPL"])],
    data: PriceIn,
    user: CurrentUser,
    db: Database,
):
    return await price_service.set_price(db, symbol.upper(), data.price)


@router.get(
    "",
    response_model=list[PriceOut],
    summary="List all prices",
    responses=error_responses(401),
)
async def list_prices(user: CurrentUser, db: Database):
    return await price_service.list_prices(db)
