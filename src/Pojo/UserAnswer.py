from typing import Optional

from pydantic import BaseModel, Field, conint

class AnswerSubmitReq(BaseModel):
    question_id: int
    score: conint(ge=0, le=100)          # 0-100 整数
    answer_text: str                     # 用户答案原文
    is_correct: bool
    duration_ms: Optional[int] = Field(None, ge=0, description="耗时（毫秒），可空")