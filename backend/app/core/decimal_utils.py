from decimal import Decimal

from bson.decimal128 import Decimal128


def d128(value: Decimal) -> Decimal128:
    """Convert Python Decimal to MongoDB Decimal128."""
    if not isinstance(value, Decimal):
        raise TypeError("Expected Decimal. Avoid float for financial values.")

    return Decimal128(value)


def to_dec(value: Decimal128 | Decimal | None) -> Decimal:
    """Convert MongoDB Decimal128 to Python Decimal."""
    if value is None:
        return Decimal("0")

    if isinstance(value, Decimal128):
        return value.to_decimal()

    if isinstance(value, Decimal):
        return value

    raise TypeError(f"Unsupported decimal value: {type(value).__name__}")