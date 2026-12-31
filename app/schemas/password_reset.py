from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
)


class ForgotPasswordRequest(BaseModel):

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class ResetPasswordRequest(BaseModel):

    token: str = Field(
        min_length=32,
        max_length=256,
    )

    new_password: str = Field(
        min_length=12,
        max_length=128,
    )


class PasswordResetResponse(BaseModel):

    message: str
