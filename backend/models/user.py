"""
user.py — User Pydantic models + MongoDB document schema.

Roles:
  guest  — read-only dashboard access
  user   — can scan URLs/IPs, generate reports
  admin  — full access: user management, audit logs, delete
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRole(str, Enum):
    GUEST = "guest"
    USER  = "user"
    ADMIN = "admin"


# ── Request / Response schemas ────────────────────────────────────────────────

class UserRegister(BaseModel):
    username:  str       = Field(..., min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    email:     EmailStr
    password:  str       = Field(..., min_length=8, max_length=72)
    full_name: Optional[str] = Field(None, max_length=100)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    email:    EmailStr
    password: str


class TokenRefresh(BaseModel):
    refresh_token: str


class UserResponse(BaseModel):
    id:         str
    username:   str
    email:      str
    full_name:  Optional[str]
    role:       UserRole
    is_active:  bool
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int             # seconds


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role:      Optional[UserRole] = None
    is_active: Optional[bool] = None


# ── MongoDB document builder ───────────────────────────────────────────────────

def build_user_document(
    username: str,
    email: str,
    hashed_password: str,
    full_name: Optional[str] = None,
    role: UserRole = UserRole.USER,
) -> dict:
    """Create a new user document ready to insert into MongoDB."""
    now = datetime.now(timezone.utc)
    return {
        "_id":             username,          # use username as _id for uniqueness
        "username":        username,
        "email":           email,
        "hashed_password": hashed_password,
        "full_name":       full_name,
        "role":            role.value,
        "is_active":       True,
        "created_at":      now,
        "updated_at":      now,
        "last_login":      None,
        "failed_logins":   0,
        "refresh_tokens":  [],               # list of valid refresh token JTIs
    }


def user_doc_to_response(doc: dict) -> dict:
    """Convert a raw MongoDB document to a UserResponse-compatible dict."""
    return {
        "id":         doc["_id"],
        "username":   doc["username"],
        "email":      doc["email"],
        "full_name":  doc.get("full_name"),
        "role":       doc.get("role", "user"),
        "is_active":  doc.get("is_active", True),
        "created_at": doc.get("created_at", datetime.now(timezone.utc)),
        "last_login": doc.get("last_login"),
    }
