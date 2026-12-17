from fastapi import APIRouter

from app.deps import CurrentUser, Database
from app.schemas.common import error_responses
from app.schemas.wallet import WalletOut
from app.services import wallet as wallet_service

router = APIRouter(prefix="/wallet", tags=["Wallet"])


@router.get(
    "/balance",
    response_model=WalletOut,
    summary="Get your wallet balance",
    responses=error_responses(401, 404),
)
async def get_balance(user: CurrentUser, db: Database):
    return await wallet_service.get_wallet(db, user["_id"])
