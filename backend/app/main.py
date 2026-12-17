from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient, ASCENDING, DESCENDING

from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")

        db = client[settings.db_name]

        # Users
        await db.users.create_index(
            [("email", ASCENDING)],
            unique=True,
        )

        # Wallets
        await db.wallets.create_index(
            [("user_id", ASCENDING)],
            unique=True,
        )

        # Positions
        await db.positions.create_index(
            [
                ("user_id", ASCENDING),
                ("symbol", ASCENDING),
            ],
            unique=True,
        )

        # Transactions
        await db.transactions.create_index(
            [
                ("user_id", ASCENDING),
                ("created_at", DESCENDING),
            ],
        )

        await db.transactions.create_index(
            [
                ("user_id", ASCENDING),
                ("type", ASCENDING),
            ],
        )

        await db.transactions.create_index(
            [
                ("user_id", ASCENDING),
                ("symbol", ASCENDING),
            ],
        )

        # Prices
        await db.prices.create_index(
            [("symbol", ASCENDING)],
            unique=True,
        )

        app.state.mongo_client = client
        app.state.database = db

        yield

    finally:
        await client.close()


app = FastAPI(
    title="Wallet API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "wallet-api",
    }