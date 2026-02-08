from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.communication_log import CommunicationChannel, CommunicationStatus


class CommunicationLog(BaseModel):
    id: int
    recipient: str
    channel: CommunicationChannel
    template_key: str
    subject: Optional[str] = None
    body_preview: Optional[str] = None
    sent_at: datetime
    status: CommunicationStatus

    class Config:
        from_attributes = True
