from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo import AsyncMongoClient

from app.core.config import settings
from app.core.errors import AppError
from app.db import ensure_indexes
from app.routers import auth, pnl, prices, transactions, wallet

DESCRIPTION = """
A mini wallet and trading ledger.

### How to try it here
1. **POST /auth/register** with a name, email and password.
2. **POST /auth/login** and copy the `access_token` from the response.
3. Click **Authorize** (top right), paste the token, click **Authorize**.
4. Call any endpoint. Try **POST /transactions** with the deposit example first.

### Conventions
- Money and quantities are sent and returned as **strings** (e.g. `"1250.00"`)
  so they stay exact. Numbers are also accepted on input.
- Errors look like `{"detail": {"code": "INSUFFICIENT_BALANCE", "message": "..."}}`.
- P&L uses the **average cost** method.
"""

TAGS = [
    {"name": "Auth", "description": "Register and log in. The only endpoints that don't need a token."},
    {"name": "Wallet", "description": "Your wallet balance."},
    {"name": "Transactions", "description": "Deposit, withdraw, buy, sell, and your history."},
    {"name": "Prices", "description": "Locally stored market prices used for unrealized P&L."},
    {"name": "P&L", "description": "Realized, unrealized and total profit and loss."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # tz_aware=True returns datetimes as UTC-aware, so the API sends "+00:00".
    client = AsyncMongoClient(settings.mongo_uri, tz_aware=True)

    try:
        await client.admin.command("ping")

        db = client[settings.db_name]
        await ensure_indexes(db)

        app.state.mongo_client = client
        app.state.database = db

        yield

    finally:
        await client.close()


app = FastAPI(
    title="Wallet & Trading Ledger API",
    version="1.0.0",
    description=DESCRIPTION,
    openapi_tags=TAGS,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": {"code": exc.code, "message": exc.message}},
        headers=exc.headers,
    )


app.include_router(auth.router)
app.include_router(wallet.router)
app.include_router(transactions.router)
app.include_router(prices.router)
app.include_router(pnl.router)


@app.get("/health", include_in_schema=False)
async def health():
    return {
        "status": "healthy",
        "service": "wallet-api",
    }
