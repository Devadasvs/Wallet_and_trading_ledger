import re
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.common import Money, ObjectIdStr

_SYMBOL_RE = re.compile(r"^[A-Z0-9.\-]{1,10}$")


def normalize_symbol(value: str) -> str:
    symbol = value.strip().upper()
    if not _SYMBOL_RE.fullmatch(symbol):
        raise ValueError("Symbol must be 1-10 characters: letters, digits, '.' or '-'.")
    return symbol


Symbol = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(normalize_symbol)]
Amount = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=2)]
Quantity = Annotated[Decimal, Field(gt=0, max_digits=20, decimal_places=8)]
Price = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=4)]


class TransactionType(str, Enum):
    deposit = "deposit"
    withdraw = "withdraw"
    buy = "buy"
    sell = "sell"


class _TxBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DepositIn(_TxBase):
    type: Literal["deposit"]
    amount: Amount


class WithdrawIn(_TxBase):
    type: Literal["withdraw"]
    amount: Amount


class BuyIn(_TxBase):
    type: Literal["buy"]
    symbol: Symbol
    quantity: Quantity
    price: Price


class SellIn(_TxBase):
    type: Literal["sell"]
    symbol: Symbol
    quantity: Quantity
    price: Price


# The "type" field picks the model, so a buy without a symbol is a 422.
TransactionIn = Annotated[
    DepositIn | WithdrawIn | BuyIn | SellIn,
    Field(discriminator="type"),
]


class TransactionOut(BaseModel):
    id: ObjectIdStr
    type: TransactionType
    symbol: str | None = None
    quantity: Decimal | None = None
    price: Decimal | None = None
    amount: Money = Field(description="Cash moved in or out of the wallet")
    balance_after: Money = Field(description="Wallet balance right after this transaction")
    created_at: datetime


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    page: int
    page_size: int


TRANSACTION_EXAMPLES = {
    "deposit": {
        "summary": "Deposit",
        "value": {"type": "deposit", "amount": "5000.00"},
    },
    "withdraw": {
        "summary": "Withdraw",
        "value": {"type": "withdraw", "amount": "1000.00"},
    },
    "buy": {
        "summary": "Buy",
        "value": {"type": "buy", "symbol": "AAPL", "quantity": "10", "price": "180.50"},
    },
    "sell": {
        "summary": "Sell",
        "value": {"type": "sell", "symbol": "AAPL", "quantity": "5", "price": "190.00"},
    },
}
