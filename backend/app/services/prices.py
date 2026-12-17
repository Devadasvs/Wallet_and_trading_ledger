from datetime import datetime, timezone
from decimal import Decimal

from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.core.decimal_utils import d128, to_dec


def _serialize(doc: dict) -> dict:
    return {
        "symbol": doc["symbol"],
        "price": to_dec(doc["price"]),
        "updated_at": doc["updated_at"],
    }


async def set_price(db: AsyncDatabase, symbol: str, price: Decimal) -> dict:
    doc = await db.prices.find_one_and_update(
        {"symbol": symbol},
        {"$set": {"price": d128(price), "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return _serialize(doc)


async def list_prices(db: AsyncDatabase) -> list[dict]:
    return [_serialize(doc) async for doc in db.prices.find().sort("symbol", 1)]
