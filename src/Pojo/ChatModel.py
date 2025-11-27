from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

# ---- 消息 ----
class MessageOut(BaseModel):
    id: int
    role: str
    content: dict
    token_in: int
    token_out: int
    finish_reason: Optional[str] = None
    created_at: datetime

    class Config:
        orm_mode = True


class MessageCreate(BaseModel):
    role: str = Field(..., regex="^(system|user|assistant|tool)$")
    content: dict
    token_in: int = 0
    token_out: int = 0
    finish_reason: Optional[str] = None


# ---- 会话 ----
class SessionCreate(BaseModel):
    title: str = ""
    model_name: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    top_p: float = 1.0
    max_tokens: int = 2048


class SessionOut(BaseModel):
    id: int
    title: str
    model_name: str
    temperature: float
    top_p: float
    max_tokens: int
    created_at: datetime
    updated_at: datetime
    messages: List[MessageOut] = []   # 一次性带出消息

    class Config:
        orm_mode = True