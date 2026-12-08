from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import UserRole


class RegisterRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=15, examples=["05001234567"])
    full_name: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128, examples=["kahve123"])

    @field_validator("phone_number")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        if phone.startswith("+90"):
            phone = "0" + phone[3:]
        if not phone.isdigit() or len(phone) not in (10, 11):
            raise ValueError("Geçerli bir GSM numarası giriniz.")
        return phone


class VerifyOtpRequest(RegisterRequest):
    otp: str = Field(min_length=4, max_length=6, examples=["1234"])


class LoginRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=15, examples=["05001234567"])
    password: str = Field(min_length=6, max_length=128, examples=["kahve123"])

    @field_validator("phone_number")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        phone = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        return "0" + phone[3:] if phone.startswith("+90") else phone


class RefreshRequest(BaseModel):
    refresh_token: str


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    preferences: dict | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    phone_number: str
    full_name: str
    email: str | None
    role: UserRole
    preferences: dict | None
    is_profile_completed: bool


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
