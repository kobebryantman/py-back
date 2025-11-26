# schemas/interview.py
from pydantic import BaseModel
from typing import Optional, List


class ConversationItem(BaseModel):
    round: int
    question: str
    answer_text: Optional[str]

    # 多模态分析
    audio_emotion: Optional[str] = None
    video_emotion: Optional[str] = None
    audio_sentiment_score: Optional[float] = None
    video_sentiment_score: Optional[float] = None

    duration: Optional[float] = None

    class Config:
        orm_mode = True
