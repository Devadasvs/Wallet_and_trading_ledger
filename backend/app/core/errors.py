class AppError(Exception):
    """Base class for errors that map to a clean JSON response.

    Services raise these; one exception handler in main.py turns them into
    {"detail": {"code": ..., "message": ...}} with the right status code.
    """

    status_code: int = 400
    code: str = "BAD_REQUEST"
    message: str = "Bad request"
    headers: dict[str, str] | None = None

    def __init__(self, message: str | None = None):
        self.message = message or self.message
        super().__init__(self.message)


class InsufficientBalance(AppError):
    status_code = 400
    code = "INSUFFICIENT_BALANCE"
    message = "Wallet balance is too low for this transaction."


class InsufficientHoldings(AppError):
    status_code = 400
    code = "INSUFFICIENT_HOLDINGS"
    message = "You don't hold enough of this symbol to sell that quantity."


class AmountTooSmall(AppError):
    status_code = 422
    code = "AMOUNT_TOO_SMALL"
    message = "quantity x price rounds to 0.00. Use a larger quantity or price."


class InvalidDateRange(AppError):
    status_code = 422
    code = "INVALID_DATE_RANGE"
    message = "'from' must be earlier than or equal to 'to'."


class EmailAlreadyRegistered(AppError):
    status_code = 409
    code = "EMAIL_ALREADY_REGISTERED"
    message = "An account with this email already exists."


class InvalidCredentials(AppError):
    status_code = 401
    code = "INVALID_CREDENTIALS"
    message = "Incorrect email or password."
    headers = {"WWW-Authenticate": "Bearer"}


class NotAuthenticated(AppError):
    status_code = 401
    code = "NOT_AUTHENTICATED"
    message = "Missing or invalid access token."
    headers = {"WWW-Authenticate": "Bearer"}


class WalletNotFound(AppError):
    status_code = 404
    code = "WALLET_NOT_FOUND"
    message = "Wallet not found for this user."
