from decimal import Decimal
from typing import Annotated

from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, Field


def _object_id_to_str(value):
    return str(value) if isinstance(value, ObjectId) else value


# Lets response models accept a Mongo ObjectId and send it as a string.
ObjectIdStr = Annotated[str, BeforeValidator(_object_id_to_str)]

# Money in responses: Decimal, serialized as a JSON string so it stays exact.
Money = Annotated[Decimal, Field(examples=["1250.00"])]


class ErrorDetail(BaseModel):
    code: str = Field(examples=["INSUFFICIENT_BALANCE"])
    message: str = Field(examples=["Wallet balance is too low for this transaction."])


class ErrorResponse(BaseModel):
    detail: ErrorDetail


_ERROR_DESCRIPTIONS = {
    400: "Business rule failed (insufficient balance or holdings)",
    401: "Missing, invalid or expired token, or wrong credentials",
    404: "Not found",
    409: "Conflict (email already registered)",
}


def error_responses(*codes: int) -> dict:
    """OpenAPI `responses=` entries that document our standard error body."""
    return {
        code: {"model": ErrorResponse, "description": _ERROR_DESCRIPTIONS[code]}
        for code in codes
    }
