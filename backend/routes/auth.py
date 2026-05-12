"""
routes/auth.py — Authentication endpoints.

POST /auth/register  — create account (default role: user)
POST /auth/login     — return access + refresh tokens
POST /auth/refresh   — issue new access token
GET  /auth/me        — current user profile
POST /auth/logout    — invalidate refresh token
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from passlib.context import CryptContext

from config import settings
from database import get_db
from middleware.auth_middleware import get_current_user
from models.user import (
    TokenRefresh,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    build_user_document,
    user_doc_to_response,
)

logger     = logging.getLogger(__name__)
router     = APIRouter()
pwd_ctx    = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _hash_password(password: str) -> str:
    return pwd_ctx.hash(password)


def _verify_password(plain: str, hashed: str) -> bool:
    return pwd_ctx.verify(plain, hashed)


def _create_token(
    sub: str,
    token_type: str,
    expires_delta: timedelta,
    jti: Optional[str] = None,
) -> str:
    jti = jti or str(uuid.uuid4())
    payload = {
        "sub":  sub,
        "type": token_type,
        "jti":  jti,
        "iat":  datetime.now(timezone.utc),
        "exp":  datetime.now(timezone.utc) + expires_delta,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _make_tokens(username: str) -> tuple[str, str, str]:
    """Return (access_token, refresh_token, refresh_jti)."""
    access = _create_token(
        sub=username,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    refresh_jti = str(uuid.uuid4())
    refresh = _create_token(
        sub=username,
        token_type="refresh",
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        jti=refresh_jti,
    )
    return access, refresh, refresh_jti


def _response_envelope(data, message: str = "OK") -> dict:
    return {
        "success":   True,
        "data":      data,
        "message":   message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ── POST /auth/register ───────────────────────────────────────────────────────

@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Register a new user")
async def register(body: UserRegister, db=Depends(get_db)):
    # Check uniqueness
    if await db.users.find_one({"email": body.email}):
        raise HTTPException(status_code=409, detail="Email already registered")
    if await db.users.find_one({"username": body.username}):
        raise HTTPException(status_code=409, detail="Username already taken")

    hashed = _hash_password(body.password)
    doc    = build_user_document(
        username=body.username,
        email=body.email,
        hashed_password=hashed,
        full_name=body.full_name,
    )

    await db.users.insert_one(doc)
    logger.info("User registered: %s (%s)", body.username, body.email)

    return _response_envelope(
        data=user_doc_to_response(doc),
        message="Account created successfully",
    )


# ── POST /auth/login ──────────────────────────────────────────────────────────

@router.post("/login", summary="Login and receive tokens")
async def login(body: UserLogin, db=Depends(get_db)):
    user = await db.users.find_one({"email": body.email})
    if not user or not _verify_password(body.password, user["hashed_password"]):
        # Increment failed login counter (brute-force defence)
        if user:
            await db.users.update_one(
                {"_id": user["_id"]},
                {"$inc": {"failed_logins": 1}},
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(status_code=403, detail="Account is disabled")

    access, refresh, jti = _make_tokens(user["_id"])
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    # Store refresh JTI in user document (allows server-side invalidation)
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set":  {"last_login": datetime.now(timezone.utc), "failed_logins": 0},
            "$push": {"refresh_tokens": {"jti": jti, "created_at": datetime.now(timezone.utc)}},
        },
    )

    logger.info("User logged in: %s", user["username"])
    return _response_envelope(
        data=TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=expires_in,
        ).model_dump(),
        message="Login successful",
    )


# ── POST /auth/refresh ────────────────────────────────────────────────────────

@router.post("/refresh", summary="Refresh access token")
async def refresh_token(body: TokenRefresh, db=Depends(get_db)):
    try:
        payload = jwt.decode(
            body.refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Not a refresh token")

    username = payload["sub"]
    jti      = payload["jti"]

    # Verify JTI is still valid (not logged out)
    user = await db.users.find_one(
        {"_id": username, "refresh_tokens.jti": jti}
    )
    if not user:
        raise HTTPException(status_code=401, detail="Refresh token has been revoked")

    # Issue new access token only (keep refresh token)
    new_access = _create_token(
        sub=username,
        token_type="access",
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    return _response_envelope(
        data={"access_token": new_access, "token_type": "bearer", "expires_in": expires_in},
        message="Token refreshed",
    )


# ── GET /auth/me ──────────────────────────────────────────────────────────────

@router.get("/me", summary="Get current user profile")
async def get_me(current_user: dict = Depends(get_current_user)):
    return _response_envelope(
        data=user_doc_to_response(current_user),
        message="Profile fetched",
    )


# ── POST /auth/logout ─────────────────────────────────────────────────────────

@router.post("/logout", summary="Logout and invalidate refresh token")
async def logout(body: TokenRefresh, db=Depends(get_db), current_user: dict = Depends(get_current_user)):
    try:
        payload = jwt.decode(
            body.refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        jti = payload.get("jti")
    except jwt.InvalidTokenError:
        jti = None

    if jti:
        await db.users.update_one(
            {"_id": current_user["_id"]},
            {"$pull": {"refresh_tokens": {"jti": jti}}},
        )
    logger.info("User logged out: %s", current_user["username"])
    return _response_envelope(data=None, message="Logged out successfully")
