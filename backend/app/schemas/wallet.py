from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import Money


class WalletOut(BaseModel):
    balance: Money
    updated_at: datetime
