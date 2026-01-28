from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel


class AssessmentBase(BaseModel):
    assessment_type: str
    related_id: Optional[int] = None
    status: str = "completed"
    assessment_data: Dict[str, Any]


class AssessmentCreate(AssessmentBase):
    pass


class AssessmentUpdate(BaseModel):
    status: Optional[str] = None
    assessment_data: Optional[Dict[str, Any]] = None
    completed_at: Optional[datetime] = None


class AssessmentRead(AssessmentBase):
    id: int
    user_id: int
    started_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AssessmentStats(BaseModel):
    total_assessments: int
    assessment_types: Dict[str, int]
    average_score: Optional[float] = None
