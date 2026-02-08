from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission
from app.schemas.role import (
    Role as RoleSchema,
    RoleCreate,
    RoleUpdate,
    RoleList,
    Permission as PermissionSchema,
)
from app.api.deps import require_admin
from app.core.audit import log_audit

router = APIRouter()


@router.get("/permissions", response_model=List[PermissionSchema])
async def list_permissions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """List all available permissions."""
    stmt = select(Permission).order_by(Permission.category, Permission.name)
    result = await db.execute(stmt)
    permissions = result.scalars().all()
    return permissions


@router.get("/", response_model=List[RoleList])
async def list_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """List all roles with permission counts."""
    stmt = (
        select(
            Role,
            func.count(Permission.id).label("permission_count")
        )
        .outerjoin(Role.permissions)
        .group_by(Role.id)
        .order_by(Role.name)
    )
    result = await db.execute(stmt)
    rows = result.all()

    roles_list = []
    for role, perm_count in rows:
        roles_list.append(RoleList(
            id=role.id,
            name=role.name,
            description=role.description,
            is_system_role=role.is_system_role,
            permission_count=perm_count or 0
        ))

    return roles_list


@router.get("/{role_id}", response_model=RoleSchema)
async def get_role(
    role_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Get role details with permissions."""
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role_id)
    )
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")

    return role


@router.post("/", response_model=RoleSchema, status_code=status.HTTP_201_CREATED)
async def create_role(
    role_in: RoleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new role with permissions."""
    # Check if role name already exists
    stmt = select(Role).where(Role.name == role_in.name)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role with name '{role_in.name}' already exists"
        )

    # Create role
    role = Role(
        name=role_in.name,
        description=role_in.description,
        is_system_role=False  # User-created roles are never system roles
    )

    # Add permissions
    if role_in.permission_ids:
        stmt = select(Permission).where(Permission.id.in_(role_in.permission_ids))
        result = await db.execute(stmt)
        permissions = result.scalars().all()
        role.permissions = list(permissions)

    db.add(role)
    await db.commit()
    await db.refresh(role)

    # Reload with permissions
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role.id)
    )
    result = await db.execute(stmt)
    role = result.scalar_one()

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Role",
        entity_id=role.id,
        action="create",
        after_json={"name": role.name, "permission_count": len(role.permissions)},
    )

    return role


@router.patch("/{role_id}", response_model=RoleSchema)
async def update_role(
    role_id: int,
    role_in: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update a role."""
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role_id)
    )
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")

    if role.is_system_role and role_in.name and role_in.name != role.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot rename system roles"
        )

    before_json = {"name": role.name, "permission_count": len(role.permissions)}

    update_data = role_in.model_dump(exclude_unset=True)

    # Update basic fields
    if "name" in update_data and update_data["name"]:
        role.name = update_data["name"]
    if "description" in update_data:
        role.description = update_data["description"]

    # Update permissions
    if "permission_ids" in update_data and update_data["permission_ids"] is not None:
        stmt = select(Permission).where(Permission.id.in_(update_data["permission_ids"]))
        result = await db.execute(stmt)
        permissions = result.scalars().all()
        role.permissions = list(permissions)

    await db.commit()
    await db.refresh(role)

    # Reload with permissions
    stmt = (
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role.id)
    )
    result = await db.execute(stmt)
    role = result.scalar_one()

    after_json = {"name": role.name, "permission_count": len(role.permissions)}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Role",
        entity_id=role.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return role


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete a role."""
    stmt = select(Role).where(Role.id == role_id)
    result = await db.execute(stmt)
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")

    if role.is_system_role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete system roles"
        )

    # Check if any users have this role
    stmt = select(func.count(User.id)).where(User.role_id == role_id)
    result = await db.execute(stmt)
    user_count = result.scalar()

    if user_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete role: {user_count} user(s) are assigned to this role"
        )

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Role",
        entity_id=role.id,
        action="delete",
        before_json={"name": role.name},
    )

    await db.delete(role)
    await db.commit()
