"""P&L math using the average cost method.

The pure functions at the top don't touch the database, so the tests can
check the math directly. `get_pnl_summary` loads data and uses them.

Average cost rules:
- Buy:  new_avg = (qty * avg + q * price) / (qty + q)
- Sell: realized += (price - avg) * q; avg stays the same; qty -= q
        (avg resets to 0 when the position is fully closed)
- Unrealized = (current_price - avg) * qty
"""

from dataclasses import dataclass
from decimal import Decimal

from pymongo.asynchronous.database import AsyncDatabase

from app.core.decimal_utils import money, to_dec

ZERO = Decimal("0")
AVG_COST_PLACES = Decimal("0.0001")


def apply_buy(qty: Decimal, avg: Decimal, q: Decimal, price: Decimal) -> tuple[Decimal, Decimal]:
    """Return (new_quantity, new_avg_cost) after buying q units at price."""
    new_qty = qty + q
    new_avg = (qty * avg + q * price) / new_qty
    return new_qty, new_avg


def apply_sell(
    qty: Decimal, avg: Decimal, q: Decimal, price: Decimal
) -> tuple[Decimal, Decimal, Decimal]:
    """Return (new_quantity, new_avg_cost, realized_pnl) after selling q units at price."""
    if q > qty:
        raise ValueError("Cannot sell more than the quantity held")

    realized = (price - avg) * q
    new_qty = qty - q
    new_avg = avg if new_qty > 0 else ZERO
    return new_qty, new_avg, realized


def unrealized_pnl(qty: Decimal, avg: Decimal, current_price: Decimal | None) -> Decimal:
    """Paper P&L on what is still held. No price set means no unrealized P&L."""
    if current_price is None or qty == 0:
        return ZERO
    return (current_price - avg) * qty


@dataclass
class Position:
    symbol: str
    quantity: Decimal
    avg_cost: Decimal
    realized_pnl: Decimal


def summarize(positions: list[Position], prices: dict[str, Decimal]) -> dict:
    """Build the /pnl response from positions and current prices."""
    rows = []
    total_realized = ZERO
    total_unrealized = ZERO

    for pos in sorted(positions, key=lambda p: p.symbol):
        current_price = prices.get(pos.symbol)
        unrealized = unrealized_pnl(pos.quantity, pos.avg_cost, current_price)

        total_realized += pos.realized_pnl
        total_unrealized += unrealized

        rows.append(
            {
                "symbol": pos.symbol,
                "quantity": pos.quantity,
                "avg_cost": pos.avg_cost.quantize(AVG_COST_PLACES),
                "current_price": current_price,
                "realized_pnl": money(pos.realized_pnl),
                "unrealized_pnl": money(unrealized),
                "total_pnl": money(pos.realized_pnl + unrealized),
            }
        )

    return {
        "method": "average_cost",
        "realized_pnl": money(total_realized),
        "unrealized_pnl": money(total_unrealized),
        "total_pnl": money(total_realized + total_unrealized),
        "positions": rows,
    }


async def get_pnl_summary(db: AsyncDatabase, user_id) -> dict:
    positions = [
        Position(
            symbol=doc["symbol"],
            quantity=to_dec(doc.get("quantity")),
            avg_cost=to_dec(doc.get("avg_cost")),
            realized_pnl=to_dec(doc.get("realized_pnl")),
        )
        async for doc in db.positions.find({"user_id": user_id})
    ]

    symbols = [p.symbol for p in positions]
    prices = {
        doc["symbol"]: to_dec(doc["price"])
        async for doc in db.prices.find({"symbol": {"$in": symbols}})
    }

    return summarize(positions, prices)
