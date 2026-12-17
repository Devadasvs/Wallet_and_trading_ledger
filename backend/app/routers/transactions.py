from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Body, Query, status

from app.deps import CurrentUser, Database, MongoClient
from app.schemas.common import error_responses
from app.schemas.transactions import (
    TRANSACTION_EXAMPLES,
    TransactionIn,
    TransactionOut,
    TransactionPage,
    TransactionType,
)
from app.services import transactions as tx_service

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post(
    "",
    response_model=TransactionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Deposit, withdraw, buy or sell",
    description=(
        "Pick an example from the dropdown.\n\n"
        "- **deposit / withdraw** take `amount`.\n"
        "- **buy / sell** take `symbol`, `quantity` and `price`; the wallet is "
        "debited or credited `quantity x price` (rounded to 2 decimals).\n\n"
        "Withdraw and buy fail with `INSUFFICIENT_BALANCE` if the wallet can't cover them. "
        "Sell fails with `INSUFFICIENT_HOLDINGS` if you hold less than `quantity`."
    ),
    responses=error_responses(400, 401),
)
async def create_transaction(
    data: Annotated[TransactionIn, Body(openapi_examples=TRANSACTION_EXAMPLES)],
    user: CurrentUser,
    client: MongoClient,
    db: Database,
):
    return await tx_service.create_transaction(client, db, user["_id"], data)


@router.get(
    "",
    response_model=TransactionPage,
    summary="List your transactions",
    description="Newest first. All filters are optional and can be combined.",
    responses=error_responses(401),
)
async def list_transactions(
    user: CurrentUser,
    db: Database,
    page: Annotated[int, Query(ge=1, description="Page number, starting at 1")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page (max 100)")] = 20,
    tx_type: Annotated[TransactionType | None, Query(alias="type")] = None,
    symbol: Annotated[str | None, Query(max_length=10, examples=["AAPL"])] = None,
    date_from: Annotated[
        datetime | None,
        Query(alias="from", description="Start of range (inclusive), ISO 8601", examples=["2026-12-01T00:00:00Z"]),
    ] = None,
    date_to: Annotated[
        datetime | None,
        Query(alias="to", description="End of range (inclusive), ISO 8601", examples=["2026-12-31T23:59:59Z"]),
    ] = None,
):
    return await tx_service.list_transactions(
        db,
        user["_id"],
        page=page,
        page_size=page_size,
        tx_type=tx_type,
        symbol=symbol,
        date_from=date_from,
        date_to=date_to,
    )
