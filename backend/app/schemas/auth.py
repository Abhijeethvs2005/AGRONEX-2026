from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


def _normalize_optional_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class AuthRegisterRequest(BaseModel):
    """Request schema for farmer registration via Supabase Auth."""

    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=20)
    preferred_language: Literal["en", "kn"] = "en"
    state: str = Field(default="Karnataka", min_length=2, max_length=80)
    district: Optional[str] = Field(default=None, max_length=80)
    village: Optional[str] = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Enter a valid email address")
        return cleaned

    @field_validator("full_name", "state")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Must contain at least 2 characters")
        return cleaned

    @field_validator("phone", "district", "village", mode="before")
    @classmethod
    def clean_optional_fields(cls, value: Optional[str]) -> Optional[str]:
        return _normalize_optional_str(value)


class AuthLoginRequest(BaseModel):
    """Request schema for farmer login via Supabase Auth."""

    email: str = Field(..., min_length=5, max_length=254)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if "@" not in cleaned:
            raise ValueError("Enter a valid email address")
        return cleaned


class AuthUserSummary(BaseModel):
    """Authenticated user identity summary returned alongside session tokens."""

    user_id: str
    email: Optional[str] = None
    role: str = "authenticated"
    onboarding_completed: bool = False


class AuthSessionResponse(BaseModel):
    """Authentication response carrying actual Supabase session tokens."""

    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: Optional[int] = None
    user: AuthUserSummary


class AuthRegisterResponse(BaseModel):
    """Registration response returned directly from Supabase Auth sign-up outcome."""

    user_id: str
    email: Optional[str] = None
    profile_initialized: bool
    email_confirmation_required: bool
    session: Optional[AuthSessionResponse] = None


class LogoutResponse(BaseModel):
    """Response confirming sign-out completion."""

    logged_out: bool
