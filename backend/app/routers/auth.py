from fastapi import APIRouter, status

from app.deps import Database, MongoClient
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.common import error_responses
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Creates the user and their wallet (balance 0.00) in one transaction.",
    responses=error_responses(409),
)
async def register(data: RegisterIn, client: MongoClient, db: Database):
    user = await auth_service.register_user(client, db, data)
    return {
        "id": user["_id"],
        "name": user["name"],
        "email": user["email"],
        "created_at": user["created_at"],
    }


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Log in and get a JWT",
    description=(
        "Returns an `access_token`. Click **Authorize** at the top of this page "
        "and paste it to call the protected endpoints."
    ),
    responses=error_responses(401),
)
async def login(data: LoginIn, db: Database):
    return await auth_service.login(db, data)
