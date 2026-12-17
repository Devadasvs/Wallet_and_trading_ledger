from fastapi import APIRouter

from app.deps import CurrentUser, Database
from app.schemas.common import error_responses
from app.schemas.pnl import PnLSummary
from app.services import pnl as pnl_service

router = APIRouter(prefix="/pnl", tags=["P&L"])


@router.get(
    "",
    response_model=PnLSummary,
    summary="Realized, unrealized and total P&L",
    description=(
        "Uses the **average cost** method. Includes a per-symbol breakdown. "
        "Closed positions (quantity 0) still appear so their realized P&L counts. "
        "A symbol with no price set has `current_price: null` and unrealized P&L 0."
    ),
    responses=error_responses(401),
)
async def get_pnl(user: CurrentUser, db: Database):
    return await pnl_service.get_pnl_summary(db, user["_id"])
