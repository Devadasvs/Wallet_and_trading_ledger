from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

from app.schemas.common import ObjectIdStr

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Email = Annotated[EmailStr, AfterValidator(lambda v: v.lower())]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterIn(BaseModel):
    name: Name = Field(examples=["Devadas"])
    email: Email = Field(examples=["dev@example.com"])
    password: Password = Field(examples=["S3cure-pass"])


class LoginIn(BaseModel):
    email: Email = Field(examples=["dev@example.com"])
    password: str = Field(min_length=1, max_length=128, examples=["S3cure-pass"])


class UserOut(BaseModel):
    id: ObjectIdStr
    name: str
    email: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Seconds until the token expires", examples=[3600])
