
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo import AsyncMongoClient

from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")

        db = client[settings.db_name]

        # Create initial database indexes
        await db.users.create_index("email", unique=True)
        await db.wallets.create_index("user_id", unique=True)
        await db.transactions.create_index(
            [("user_id", 1), ("created_at", -1)]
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
