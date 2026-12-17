from datetime import datetime, timezone
from decimal import Decimal

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError
from starlette.concurrency import run_in_threadpool

from app.core.decimal_utils import d128
from app.core.errors import EmailAlreadyRegistered, InvalidCredentials
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.schemas.auth import LoginIn, RegisterIn


async def register_user(client: AsyncMongoClient, db: AsyncDatabase, data: RegisterIn) -> dict:
    """Create the user and their wallet together: both exist, or neither does."""
    # Argon2 is slow on purpose. Run it in a thread so it doesn't block the
    # event loop, and before the transaction so the txn stays short.
    password_hash = await run_in_threadpool(hash_password, data.password)

    async def run(session):
        now = datetime.now(timezone.utc)
        user = {
            "name": data.name,
            "email": data.email,
            "password_hash": password_hash,
            "created_at": now,
        }
        result = await db.users.insert_one(user, session=session)
        user["_id"] = result.inserted_id

        await db.wallets.insert_one(
            {"user_id": result.inserted_id, "balance": d128(Decimal("0.00")), "updated_at": now},
            session=session,
        )
        return user

    try:
        async with client.start_session() as session:
            return await session.with_transaction(run)
    except DuplicateKeyError:
        raise EmailAlreadyRegistered()


async def login(db: AsyncDatabase, data: LoginIn) -> dict:
    user = await db.users.find_one({"email": data.email})

    # With no user, check a dummy hash anyway so the response takes as long
    # as a wrong password; otherwise timing would reveal which emails exist.
    hashed = user["password_hash"] if user else DUMMY_HASH
    password_ok = await run_in_threadpool(verify_password, data.password, hashed)

    if user is None or not password_ok:
        raise InvalidCredentials()

    token, expires_in = create_access_token(str(user["_id"]))
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in}
