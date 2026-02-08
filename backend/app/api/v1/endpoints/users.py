import secrets
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.user import User as UserSchema, UserCreate, UserUpdate, UserInvite, ProfileUpdate
from app.core.security import get_password_hash, verify_password
from app.api.deps import get_current_active_user, require_admin
from app.core.audit import log_audit
from app.services.email.service import send_email

router = APIRouter()


@router.get("/", response_model=List[UserSchema])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    skip: int = 0,
    limit: int = 100,
):
    """List all users (requires authentication)."""
    stmt = select(User).offset(skip).limit(limit).order_by(User.created_at.desc())
    result = await db.execute(stmt)
    users = result.scalars().all()
    return users


@router.post("/", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new user (Admin only)."""
    # Check if user already exists
    stmt = select(User).where(User.email == user_in.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    new_user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        phone=user_in.phone,
        role=user_in.role,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="User",
        entity_id=new_user.id,
        action="create",
        after_json={"email": new_user.email, "full_name": new_user.full_name, "role": new_user.role.value},
    )

    return new_user


@router.post("/invite", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def invite_user(
    user_in: UserInvite,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Invite a new user via email (Admin only). Creates user with temporary password and sends setup email."""
    # Check if user already exists
    stmt = select(User).where(User.email == user_in.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    # Generate a temporary password
    temp_password = secrets.token_urlsafe(12)

    new_user = User(
        email=user_in.email,
        hashed_password=get_password_hash(temp_password),
        full_name=user_in.full_name,
        phone=user_in.phone,
        role=user_in.role,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    # Send invitation email with temporary password
    email_body = f"""
    <h2>Welcome to RescueSync!</h2>
    <p>Hello {new_user.full_name},</p>
    <p>You have been invited to join RescueSync as a {new_user.role.value}.</p>
    <p>Your temporary login credentials are:</p>
    <ul>
        <li><strong>Email:</strong> {new_user.email}</li>
        <li><strong>Temporary Password:</strong> {temp_password}</li>
    </ul>
    <p>Please log in and change your password immediately for security.</p>
    <p>Thank you,<br>The RescueSync Team</p>
    """

    try:
        await send_email(
            to_email=new_user.email,
            subject="Welcome to RescueSync - Your Account Has Been Created",
            body=email_body,
        )
    except Exception:
        # Log but don't fail - user is created, email may have failed
        pass

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="User",
        entity_id=new_user.id,
        action="invite",
        after_json={"email": new_user.email, "full_name": new_user.full_name, "role": new_user.role.value},
    )

    return new_user


@router.get("/me", response_model=UserSchema)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
):
    """Get current user's profile."""
    return current_user


@router.patch("/me", response_model=UserSchema)
async def update_current_user_profile(
    profile_in: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update current user's profile."""
    before_json = {"email": current_user.email, "full_name": current_user.full_name, "phone": current_user.phone}

    update_data = profile_in.model_dump(exclude_unset=True, exclude={"current_password", "new_password"})

    # Handle password change
    if profile_in.new_password:
        if not profile_in.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is required to set a new password"
            )
        if not verify_password(profile_in.current_password, current_user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        update_data["hashed_password"] = get_password_hash(profile_in.new_password)

    # Check email uniqueness if changing email
    if "email" in update_data and update_data["email"] != current_user.email:
        stmt = select(User).where(User.email == update_data["email"])
        result = await db.execute(stmt)
        existing_user = result.scalar_one_or_none()
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use")

    for field, value in update_data.items():
        setattr(current_user, field, value)

    await db.commit()
    await db.refresh(current_user)

    after_json = {"email": current_user.email, "full_name": current_user.full_name, "phone": current_user.phone}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="User",
        entity_id=current_user.id,
        action="profile_update",
        before_json=before_json,
        after_json=after_json,
    )

    return current_user


@router.get("/{user_id}", response_model=UserSchema)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific user by ID."""
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return user


@router.patch("/{user_id}", response_model=UserSchema)
async def update_user(
    user_id: int,
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update a user (Admin only)."""
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    before_json = {
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role.value,
        "is_active": user.is_active
    }

    update_data = user_in.model_dump(exclude_unset=True)

    if "password" in update_data and update_data["password"]:
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

    for field, value in update_data.items():
        setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    after_json = {
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role.value,
        "is_active": user.is_active
    }

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="User",
        entity_id=user.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete a user (Admin only). Cannot delete yourself."""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    before_json = {
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
    }

    await db.delete(user)
    await db.commit()

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="User",
        entity_id=user_id,
        action="delete",
        before_json=before_json,
    )

    return None
