from pydantic import BaseModel
from typing import Optional, List
from src.Pojo.ConversationItem import ConversationItem


class InterviewRecordCreate(BaseModel):
    user_id: int
    job_id: Optional[int] = None
    conversation: List[ConversationItem]
    feedback_text: Optional[str] = None
    total_score: Optional[float] = None

    class Config:
        orm_mode = True

class InterviewRecordOut(BaseModel):
    id: int
    user_id: int
    job_id: Optional[int]
    start_time: Optional[str]
    end_time: Optional[str]
    conversation: List[ConversationItem]
    feedback_text: Optional[str]
    total_score: Optional[float]
    status: str

    created_at: str

    class Config:
        orm_mode = True

# 组合返回
# class InterviewDetail(BaseModel):
#     record: InterviewRecordOut
#     scores: List[InterviewScoreOut]

#     class Config:
#         orm_mode = True
