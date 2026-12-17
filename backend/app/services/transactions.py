"""Deposits, withdrawals, buys and sells.

Consistency approach
--------------------
Every write runs inside a MongoDB multi-document transaction
(`session.with_transaction`), because a buy or sell changes three documents:
the wallet, the position and the ledger entry. They all commit or none do.

Inside the transaction, debits are conditional updates
(`{"balance": {"$gte": cost}}` + `$inc`), so the balance check and the debit
are a single atomic step; there is no read-then-write gap.

If two requests change the same wallet or position at the same moment,
MongoDB aborts one with a write conflict and `with_transaction` reruns its
callback, which then sees the new balance. That's why the callbacks only
touch the database: they may run more than once.
"""

from datetime import datetime, timezone
from decimal import Decimal

from pymongo import DESCENDING, AsyncMongoClient, ReturnDocument
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo.asynchronous.database import AsyncDatabase

from app.core.decimal_utils import d128, money, to_dec
from app.core.errors import (
    AmountTooSmall,
    InsufficientBalance,
    InsufficientHoldings,
    InvalidDateRange,
    WalletNotFound,
)
from app.schemas.transactions import (
    BuyIn,
    DepositIn,
    SellIn,
    TransactionIn,
    TransactionType,
    WithdrawIn,
)
from app.services.pnl import ZERO, apply_buy, apply_sell


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------- writes


async def create_transaction(
    client: AsyncMongoClient, db: AsyncDatabase, user_id, data: TransactionIn
) -> dict:
    handlers = {
        "deposit": _deposit,
        "withdraw": _withdraw,
        "buy": _buy,
        "sell": _sell,
    }
    handler = handlers[data.type]

    async def run(session: AsyncClientSession) -> dict:
        return await handler(db, session, user_id, data)

    async with client.start_session() as session:
        doc = await session.with_transaction(run)

    return serialize_transaction(doc)


async def _deposit(db, session, user_id, data: DepositIn) -> dict:
    wallet = await _change_balance(db, session, user_id, data.amount)
    return await _record(
        db, session, user_id, "deposit",
        amount=data.amount, balance_after=wallet["balance"],
    )


async def _withdraw(db, session, user_id, data: WithdrawIn) -> dict:
    wallet = await _change_balance(db, session, user_id, -data.amount)
    return await _record(
        db, session, user_id, "withdraw",
        amount=data.amount, balance_after=wallet["balance"],
    )


async def _buy(db, session, user_id, data: BuyIn) -> dict:
    cost = money(data.quantity * data.price)
    if cost == 0:
        raise AmountTooSmall()

    wallet = await _change_balance(db, session, user_id, -cost)

    position_filter = {"user_id": user_id, "symbol": data.symbol}
    position = await db.positions.find_one(position_filter, session=session) or {}

    new_qty, new_avg = apply_buy(
        to_dec(position.get("quantity")),
        to_dec(position.get("avg_cost")),
        data.quantity,
        data.price,
    )

    await db.positions.update_one(
        position_filter,
        {
            "$set": {
                "quantity": d128(new_qty),
                "avg_cost": d128(new_avg),
                "updated_at": _now(),
            },
            "$setOnInsert": {"realized_pnl": d128(ZERO)},
        },
        upsert=True,
        session=session,
    )

    return await _record(
        db, session, user_id, "buy",
        amount=cost, balance_after=wallet["balance"],
        symbol=data.symbol, quantity=data.quantity, price=data.price,
    )


async def _sell(db, session, user_id, data: SellIn) -> dict:
    proceeds = money(data.quantity * data.price)
    if proceeds == 0:
        raise AmountTooSmall()

    position = await db.positions.find_one(
        {"user_id": user_id, "symbol": data.symbol}, session=session
    )
    held = to_dec(position.get("quantity")) if position else ZERO
    if position is None or held < data.quantity:
        raise InsufficientHoldings()

    new_qty, new_avg, realized = apply_sell(
        held, to_dec(position.get("avg_cost")), data.quantity, data.price
    )

    # The $gte guard repeats the holdings check inside the update itself.
    result = await db.positions.update_one(
        {"_id": position["_id"], "quantity": {"$gte": d128(data.quantity)}},
        {
            "$set": {
                "quantity": d128(new_qty),
                "avg_cost": d128(new_avg),
                "updated_at": _now(),
            },
            "$inc": {"realized_pnl": d128(realized)},
        },
        session=session,
    )
    if result.matched_count == 0:
        raise InsufficientHoldings()

    wallet = await _change_balance(db, session, user_id, proceeds)

    return await _record(
        db, session, user_id, "sell",
        amount=proceeds, balance_after=wallet["balance"],
        symbol=data.symbol, quantity=data.quantity, price=data.price,
    )


async def _change_balance(db, session, user_id, delta: Decimal) -> dict:
    """Add delta to the wallet. A negative delta only applies if the balance covers it."""
    query: dict = {"user_id": user_id}
    if delta < 0:
        query["balance"] = {"$gte": d128(-delta)}

    wallet = await db.wallets.find_one_and_update(
        query,
        {"$inc": {"balance": d128(delta)}, "$set": {"updated_at": _now()}},
        session=session,
        return_document=ReturnDocument.AFTER,
    )

    if wallet is None:
        if delta < 0:
            raise InsufficientBalance()
        raise WalletNotFound()

    return wallet


async def _record(
    db,
    session,
    user_id,
    tx_type: str,
    *,
    amount: Decimal,
    balance_after,
    symbol: str | None = None,
    quantity: Decimal | None = None,
    price: Decimal | None = None,
) -> dict:
    doc = {
        "user_id": user_id,
        "type": tx_type,
        "amount": d128(amount),
        "balance_after": balance_after,
        "created_at": _now(),
    }
    if symbol is not None:
        doc.update(symbol=symbol, quantity=d128(quantity), price=d128(price))

    result = await db.transactions.insert_one(doc, session=session)
    doc["_id"] = result.inserted_id
    return doc


# ----------------------------------------------------------------- reads


def _as_utc(value: datetime | None) -> datetime | None:
    """Treat dates sent without a timezone as UTC."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


async def list_transactions(
    db: AsyncDatabase,
    user_id,
    *,
    page: int,
    page_size: int,
    tx_type: TransactionType | None = None,
    symbol: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict:
    date_from, date_to = _as_utc(date_from), _as_utc(date_to)
    if date_from and date_to and date_from > date_to:
        raise InvalidDateRange()

    query: dict = {"user_id": user_id}
    if tx_type:
        query["type"] = tx_type.value
    if symbol:
        query["symbol"] = symbol.strip().upper()
    if date_from or date_to:
        query["created_at"] = {}
        if date_from:
            query["created_at"]["$gte"] = date_from
        if date_to:
            query["created_at"]["$lte"] = date_to

    total = await db.transactions.count_documents(query)
    cursor = (
        db.transactions.find(query)
        .sort([("created_at", DESCENDING), ("_id", DESCENDING)])
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    items = [serialize_transaction(doc) async for doc in cursor]

    return {"items": items, "total": total, "page": page, "page_size": page_size}


def serialize_transaction(doc: dict) -> dict:
    return {
        "id": doc["_id"],
        "type": doc["type"],
        "symbol": doc.get("symbol"),
        "quantity": to_dec(doc["quantity"]) if "quantity" in doc else None,
        "price": to_dec(doc["price"]) if "price" in doc else None,
        "amount": money(to_dec(doc["amount"])),
        "balance_after": money(to_dec(doc["balance_after"])),
        "created_at": doc["created_at"],
    }
