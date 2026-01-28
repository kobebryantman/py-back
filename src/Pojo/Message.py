from typing import Optional, Dict
from datetime import datetime
from pydantic import BaseModel


class MessageBase(BaseModel):
    message_type: str
    subject: Optional[str] = None
    content: str


class MessageCreate(MessageBase):
    receiver_id: int


class MessageUpdate(BaseModel):
    is_read: Optional[bool] = None


class MessageRead(MessageBase):
    id: int
    sender_id: Optional[int] = None
    receiver_id: int
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageStats(BaseModel):
    total_messages: int
    unread_messages: int
    message_types: Dict[str, int]
