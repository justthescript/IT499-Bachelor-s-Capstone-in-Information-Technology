from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from collections import defaultdict

from app.db.session import get_db
from app.core.config import settings
from app.core.security import verify_token
from app.models.user import User, UserRole
from app.schemas.user import TokenPayload

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")

# Simple in-memory rate limiting
rate_limit_storage: dict = defaultdict(lambda: {"count": 0, "reset_time": None})


def rate_limit(max_requests: int = 5, window_seconds: int = 60):
    """
    Rate limiting decorator for API endpoints.

    Args:
        max_requests: Maximum number of requests allowed
        window_seconds: Time window in seconds
    """

    async def rate_limit_check(request: Request):
        client_ip = request.client.host if request.client else "unknown"
        now = datetime.utcnow()

        if (
            rate_limit_storage[client_ip]["reset_time"] is None
            or now > rate_limit_storage[client_ip]["reset_time"]
        ):
            rate_limit_storage[client_ip]["count"] = 0
            rate_limit_storage[client_ip]["reset_time"] = now + timedelta(seconds=window_seconds)

        rate_limit_storage[client_ip]["count"] += 1

        if rate_limit_storage[client_ip]["count"] > max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
            )

    return rate_limit_check


async def get_current_user(
    db: AsyncSession = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> User:
    """Get current authenticated user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        user_id = verify_token(token, "access")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    stmt = select(User).where(User.id == int(user_id))
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get current active user."""
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")
    return current_user


def require_role(allowed_roles: list[UserRole]):
    """
    Dependency to check if user has required role.

    Args:
        allowed_roles: List of allowed user roles
    """

    async def check_role(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return current_user

    return check_role


# Common role dependencies
require_admin = require_role([UserRole.ADMIN])
require_coordinator = require_role([UserRole.ADMIN, UserRole.COORDINATOR])
require_admin_or_coordinator = require_role([UserRole.ADMIN, UserRole.COORDINATOR])
