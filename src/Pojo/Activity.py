from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel


class ActivityBase(BaseModel):
    activity_type: str
    metadata: Optional[Dict[str, Any]] = None


class ActivityCreate(ActivityBase):
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class ActivityRead(ActivityBase):
    id: int
    user_id: int
    activity_time: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    model_config = {"from_attributes": True}


class ActivityStats(BaseModel):
    total_activities: int
    activity_types: Dict[str, int]
    recent_activities: List[ActivityRead]
