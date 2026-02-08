import secrets
from datetime import timedelta, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr

from app.db.session import get_db
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    verify_token,
    get_password_hash,
)
from app.models.user import User
from app.schemas.user import Token, RefreshToken, User as UserSchema
from app.api.deps import rate_limit, get_current_active_user
from app.services.email.service import send_email

router = APIRouter()


class RegistrationRequest(BaseModel):
    """Request to register as a new user."""
    email: EmailStr
    full_name: str
    phone: str | None = None
    message: str | None = None


class ForgotPasswordRequest(BaseModel):
    """Request to reset password."""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Reset password with token."""
    token: str
    new_password: str


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit(max_requests=5, window_seconds=300))])
async def login(db: AsyncSession = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    """Authenticate user and return access and refresh tokens."""
    stmt = select(User).where(User.email == form_data.username)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)

    return Token(access_token=access_token, refresh_token=refresh_token, token_type="bearer")


@router.post("/refresh", response_model=Token)
async def refresh_token(refresh_data: RefreshToken, db: AsyncSession = Depends(get_db)):
    """Refresh access token using refresh token."""
    user_id = verify_token(refresh_data.refresh_token, "refresh")

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    stmt = select(User).where(User.id == int(user_id))
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    access_token = create_access_token(subject=user.id)
    new_refresh_token = create_refresh_token(subject=user.id)

    return Token(access_token=access_token, refresh_token=new_refresh_token, token_type="bearer")


@router.get("/me", response_model=UserSchema)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Get current user information."""
    return current_user


@router.post("/register-request", dependencies=[Depends(rate_limit(max_requests=3, window_seconds=3600))])
async def request_registration(
    request: RegistrationRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Request to register as a new user.
    Sends an email to the admin for approval.
    """
    # Check if email already exists
    stmt = select(User).where(User.email == request.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists"
        )

    # Send email to admin
    admin_email = settings.REGISTRATION_ADMIN_EMAIL if hasattr(settings, 'REGISTRATION_ADMIN_EMAIL') else "Bigdogsdontcryrescue@gmail.com"

    email_body = f"""
    <h2>New User Registration Request</h2>
    <p>A new user has requested to join RescueSync.</p>
    <h3>Details:</h3>
    <ul>
        <li><strong>Name:</strong> {request.full_name}</li>
        <li><strong>Email:</strong> {request.email}</li>
        <li><strong>Phone:</strong> {request.phone or 'Not provided'}</li>
    </ul>
    {f'<p><strong>Message:</strong> {request.message}</p>' if request.message else ''}
    <p>To approve this user, go to the Admin panel and invite them with their email address.</p>
    <p>Thank you,<br>RescueSync System</p>
    """

    try:
        await send_email(
            to_email=admin_email,
            subject=f"New Registration Request: {request.full_name}",
            body=email_body,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send registration request. Please try again later."
        )

    return {"message": "Registration request submitted. An administrator will review your request."}


@router.post("/forgot-password", dependencies=[Depends(rate_limit(max_requests=3, window_seconds=300))])
async def forgot_password(
    request: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Request a password reset.
    Sends an email with a temporary password if the user exists.
    """
    stmt = select(User).where(User.email == request.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    # Always return success to prevent email enumeration
    success_message = {"message": "If an account with that email exists, a password reset email has been sent."}

    if not user:
        return success_message

    if not user.is_active:
        return success_message

    # Generate a temporary password
    temp_password = secrets.token_urlsafe(12)
    user.hashed_password = get_password_hash(temp_password)
    await db.commit()

    # Send password reset email
    email_body = f"""
    <h2>Password Reset</h2>
    <p>Hello {user.full_name},</p>
    <p>Your password has been reset. Here is your temporary password:</p>
    <p style="font-size: 18px; font-weight: bold; background: #f3f4f6; padding: 12px; border-radius: 4px;">
        {temp_password}
    </p>
    <p>Please log in with this temporary password and change it immediately in your Profile settings.</p>
    <p>If you did not request this password reset, please contact an administrator immediately.</p>
    <p>Thank you,<br>The RescueSync Team</p>
    """

    try:
        await send_email(
            to_email=user.email,
            subject="RescueSync - Password Reset",
            body=email_body,
        )
    except Exception:
        # Don't reveal whether email was sent
        pass

    return success_message
