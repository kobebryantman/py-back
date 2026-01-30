# ---------- schemas.py ----------
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict  # ConfigDict 是 V2 的入口

# 兼容 V1/V2 的 Field
try:
    # V2
    from pydantic import field_validator
    pattern_kw = {"pattern": r"^(system|user|assistant|tool)$"}
except ImportError:  # V1
    pattern_kw = {"regex": r"^(system|user|assistant|tool)$"}

class MessageContent(BaseModel):
    text: str

class MessageCreate(BaseModel):
    role: str = Field(..., **pattern_kw)
    content: MessageContent
    token_in: int = 0
    token_out: int = 0
    finish_reason: Optional[str] = None

class ChatRequest(BaseModel):
    session_id: int
    message: MessageCreate

class MessageOut(BaseModel):
    id: int
    role: str
    content: dict
    token_in: int
    token_out: int
    finish_reason: Optional[str] = None
    created_at: datetime

    # 兼容 ORM
    model_config = ConfigDict(from_attributes=True)  # V2
    # class Config:              # V1 保留，可删
    #     orm_mode = True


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

    class Config:
        orm_mode = True   # 兼容 Tortoise ORM
        from_attributes = True