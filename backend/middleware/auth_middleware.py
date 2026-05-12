"""
auth_middleware.py — JWT authentication dependency for FastAPI routes.

Usage:
    from middleware.auth_middleware import require_role, get_current_user

    @router.get("/admin-only")
    async def admin_endpoint(user = Depends(require_role("admin"))):
        ...
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import settings
from database import get_db

logger = logging.getLogger(__name__)

# HTTPBearer extracts the token from the Authorization: Bearer <token> header
_bearer = HTTPBearer(auto_error=False)

# Role hierarchy: admin > user > guest
ROLE_LEVELS = {"guest": 0, "user": 1, "admin": 2}


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db=Depends(get_db),
) -> dict:
    """
    Validate the JWT access token and return the user document.
    Raises HTTP 401 if token is missing or invalid.
    """
    import jwt  # PyJWT

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Token type guard
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type — use access token",
        )

    user_id = payload.get("sub")
    user = await db.users.find_one({"_id": user_id})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    return user


def require_role(minimum_role: str):
    """
    Dependency factory that enforces a minimum role level.

    Example:
        Depends(require_role("admin"))   # only admins
        Depends(require_role("user"))    # users and admins
        Depends(require_role("guest"))   # all authenticated users
    """
    min_level = ROLE_LEVELS.get(minimum_role, 0)

    async def _check(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", "guest")
        user_level = ROLE_LEVELS.get(user_role, 0)
        if user_level < min_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {minimum_role}, Your role: {user_role}",
            )
        return current_user

    return _check


# Convenience shortcuts
require_guest = require_role("guest")
require_user  = require_role("user")
require_admin = require_role("admin")
