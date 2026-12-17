from pymongo.asynchronous.database import AsyncDatabase

from app.core.decimal_utils import money, to_dec
from app.core.errors import WalletNotFound


async def get_wallet(db: AsyncDatabase, user_id) -> dict:
    wallet = await db.wallets.find_one({"user_id": user_id})
    if wallet is None:
        raise WalletNotFound()

    return {
        "balance": money(to_dec(wallet["balance"])),
        "updated_at": wallet["updated_at"],
    }
