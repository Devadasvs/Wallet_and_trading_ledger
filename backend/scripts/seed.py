"""Load demo data: a user with trades in 5 symbols and a mix of profit and loss.

Run from the backend folder:
    python -m scripts.seed
or, with Docker Compose:
    docker compose exec api python -m scripts.seed

Safe to run again: it deletes the demo user's data first.
It goes through the same service functions as the API, so the same
balance and holdings rules apply.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

from pymongo import ASCENDING, AsyncMongoClient

from app.core.config import settings
from app.db import ensure_indexes
from app.schemas.auth import RegisterIn
from app.schemas.transactions import BuyIn, DepositIn, SellIn, WithdrawIn
from app.services.auth import register_user
from app.services.pnl import get_pnl_summary
from app.services.prices import set_price
from app.services.transactions import create_transaction

DEMO_NAME = "Demo User"
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo12345"

TRANSACTIONS = [
    DepositIn(type="deposit", amount=D("100000")),
    BuyIn(type="buy", symbol="AAPL", quantity=D("40"), price=D("182.50")),
    BuyIn(type="buy", symbol="MSFT", quantity=D("20"), price=D("415.00")),
    BuyIn(type="buy", symbol="TSLA", quantity=D("30"), price=D("248.00")),
    BuyIn(type="buy", symbol="INFY", quantity=D("200"), price=D("18.40")),
    BuyIn(type="buy", symbol="AAPL", quantity=D("20"), price=D("176.00")),
    SellIn(type="sell", symbol="AAPL", quantity=D("25"), price=D("195.20")),  # realized profit
    SellIn(type="sell", symbol="TSLA", quantity=D("10"), price=D("231.75")),  # realized loss
    WithdrawIn(type="withdraw", amount=D("5000")),
    BuyIn(type="buy", symbol="NVDA", quantity=D("15"), price=D("128.30")),
    SellIn(type="sell", symbol="INFY", quantity=D("200"), price=D("19.10")),  # closes INFY
]

PRICES = {
    "AAPL": D("189.40"),  # above avg cost -> unrealized profit
    "MSFT": D("402.10"),  # below avg cost -> unrealized loss
    "TSLA": D("262.00"),
    "NVDA": D("121.80"),
    "INFY": D("18.90"),
}


async def reset_demo_user(db) -> None:
    user = await db.users.find_one({"email": DEMO_EMAIL})
    if user is None:
        return
    for collection in ("wallets", "positions", "transactions"):
        await db[collection].delete_many({"user_id": user["_id"]})
    await db.users.delete_one({"_id": user["_id"]})


async def spread_over_last_month(db, user_id) -> None:
    """Give the demo history realistic dates (one every 3 days) for the date filters."""
    docs = await db.transactions.find({"user_id": user_id}).sort(
        [("created_at", ASCENDING), ("_id", ASCENDING)]
    ).to_list()
    now = datetime.now(timezone.utc)
    for i, doc in enumerate(docs):
        days_ago = (len(docs) - 1 - i) * 3
        await db.transactions.update_one(
            {"_id": doc["_id"]},
            {"$set": {"created_at": now - timedelta(days=days_ago, hours=2)}},
        )


async def main() -> None:
    client = AsyncMongoClient(settings.mongo_uri, tz_aware=True)
    try:
        db = client[settings.db_name]
        await ensure_indexes(db)
        await reset_demo_user(db)

        user = await register_user(
            client, db, RegisterIn(name=DEMO_NAME, email=DEMO_EMAIL, password=DEMO_PASSWORD)
        )
        for data in TRANSACTIONS:
            await create_transaction(client, db, user["_id"], data)
        for symbol, price in PRICES.items():
            await set_price(db, symbol, price)
        await spread_over_last_month(db, user["_id"])

        wallet = await db.wallets.find_one({"user_id": user["_id"]})
        pnl = await get_pnl_summary(db, user["_id"])

        print(f"Seeded {len(TRANSACTIONS)} transactions and {len(PRICES)} prices.")
        print(f"Login:      {DEMO_EMAIL} / {DEMO_PASSWORD}")
        print(f"Balance:    {wallet['balance'].to_decimal():.2f}")
        print(f"Realized:   {pnl['realized_pnl']}")
        print(f"Unrealized: {pnl['unrealized_pnl']}")
        print(f"Total P&L:  {pnl['total_pnl']}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
