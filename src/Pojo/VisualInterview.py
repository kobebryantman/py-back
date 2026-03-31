from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class ScheduleCreateRequest(BaseModel):
    candidate_name: str
    position: str
    start_time: datetime
    duration: int = 60
    interviewee_id: Optional[int] = None
    
class ScheduleResponse(BaseModel):
    id: int
    candidate_name: str
    position: str
    start_time: datetime
    status: str
    room_id: Optional[str]
    interviewer_name: Optional[str] = None

class EvaluateRequest(BaseModel):
    schedule_id: int
    score: float
    result: str # pass, reject, pending
    tags: List[str]
    comments: Optional[str]
    candidate_name: Optional[str]
    position_title: Optional[str]

class HistoryResponse(BaseModel):
    id: int
    candidate_name: str
    position: str
    score: float
    result: str
    tags: List[str]
    date: datetime
    summary: Optional[str]
    reviewed: bool = False

class StatsResponse(BaseModel):
    pending_count: int
    pass_rate: float
    total_interviews: int
