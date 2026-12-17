from typing import Annotated

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.errors import NotAuthenticated
from app.core.security import decode_access_token
from app.db import get_client, get_db

# HTTPBearer makes Swagger's "Authorize" button show a simple token box.
# auto_error=False so we return our own 401 instead of FastAPI's default.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Paste the `access_token` returned by `POST /auth/login`.",
)

Database = Annotated[AsyncDatabase, Depends(get_db)]
MongoClient = Annotated[AsyncMongoClient, Depends(get_client)]


async def get_current_user(
    db: Database,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict:
    if creds is None:
        raise NotAuthenticated()

    try:
        payload = decode_access_token(creds.credentials)
        user_id = ObjectId(payload["sub"])
    except (jwt.InvalidTokenError, InvalidId, KeyError, TypeError):
        raise NotAuthenticated("Invalid or expired access token.")

    user = await db.users.find_one({"_id": user_id}, {"password_hash": 0})
    if user is None:
        raise NotAuthenticated("User for this token no longer exists.")

    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]
