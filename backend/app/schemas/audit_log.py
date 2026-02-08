from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel


class AuditLog(BaseModel):
    id: int
    user_id: Optional[int] = None
    entity_type: str
    entity_id: int
    action: str
    before_json: Optional[Dict[str, Any]] = None
    after_json: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True
