from datetime import datetime

from pydantic import BaseModel
from typing import Optional, List

class QuestionBase(BaseModel):
    id: int
    title: str
    description: str
    difficulty: str   # easy / medium / hard
    category: str     # algorithm / database / system / hr ...
    tags: Optional[List[str]] = []

class QuestionCreate(QuestionBase):
    pass

class BatchCreateResp(BaseModel):
    inserted: int      # 成功条数
    total: int         # 请求条数

class QuestionRead(QuestionBase):
    pass

class QuestionUpdate(BaseModel):
    title: Optional[str]
    description: Optional[str]
    difficulty: Optional[str]
    category: Optional[str]
    tags: Optional[List[str]]


class QuestionOut(BaseModel):
    id: int
    title: str
    description: str
    difficulty: str
    category: str
    tags: Optional[str]

    class Config:
        orm_mode = True


class FavoriteOut(BaseModel):
    id: int
    question: QuestionOut
    created_at: datetime

    class Config:
        orm_mode = True