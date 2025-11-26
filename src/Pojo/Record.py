from pydantic import BaseModel
from typing import Optional

class RecordCreate(BaseModel):
    question_id: int
    user_answer: str
    correct: bool
    time_used: Optional[int]  # 秒

class RecordRead(RecordCreate):
    id: int
    user_id: int
