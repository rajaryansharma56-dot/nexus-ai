
from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)


class UserCreate(BaseModel):
    """Validate incoming user registration data."""

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Name cannot be empty.")

        return value


class UserPublic(BaseModel):
    """Define the safe user data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    email_verified: bool
    created_at: datetime


class UserLogin(BaseModel):
    """Validate user login credentials."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class EmailOTPRequest(BaseModel):
    """Validate an email OTP request."""

    email: EmailStr


class EmailOTPVerify(BaseModel):
    """Validate a submitted email OTP."""

    email: EmailStr
    otp: str = Field(pattern=r"^[0-9]{6}$")
