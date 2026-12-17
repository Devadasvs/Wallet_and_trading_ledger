from fastapi import Request
from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase


def get_client(request: Request) -> AsyncMongoClient:
    return request.app.state.mongo_client


def get_db(request: Request) -> AsyncDatabase:
    return request.app.state.database


async def ensure_indexes(db: AsyncDatabase) -> None:
    """Create all indexes. Safe to run on every start (create_index is idempotent)."""
    # Users
    await db.users.create_index([("email", ASCENDING)], unique=True)

    # Wallets: exactly one per user
    await db.wallets.create_index([("user_id", ASCENDING)], unique=True)

    # Positions: one per user per symbol
    await db.positions.create_index(
        [("user_id", ASCENDING), ("symbol", ASCENDING)],
        unique=True,
    )

    # Transactions: history is always read per user, newest first
    await db.transactions.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
    )
    await db.transactions.create_index([("user_id", ASCENDING), ("type", ASCENDING)])
    await db.transactions.create_index([("user_id", ASCENDING), ("symbol", ASCENDING)])

    # Prices
    await db.prices.create_index([("symbol", ASCENDING)], unique=True)
