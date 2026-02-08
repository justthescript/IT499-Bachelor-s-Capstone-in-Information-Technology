from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class PermissionBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    category: str


class Permission(PermissionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


class RoleCreate(RoleBase):
    permission_ids: List[int] = []


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permission_ids: Optional[List[int]] = None


class Role(RoleBase):
    id: int
    is_system_role: bool
    created_at: datetime
    updated_at: datetime
    permissions: List[Permission] = []

    class Config:
        from_attributes = True


class RoleList(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    is_system_role: bool
    permission_count: int

    class Config:
        from_attributes = True
