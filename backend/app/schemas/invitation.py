from pydantic import BaseModel, EmailStr, Field


class InvitationCreate(BaseModel):
    email: EmailStr
    role: str = Field(
        default="member",
        pattern="^(admin|member)$"
    )


class InvitationAccept(BaseModel):
    token: str = Field(
        min_length=20,
        max_length=200
    )