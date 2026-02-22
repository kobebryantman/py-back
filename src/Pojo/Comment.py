from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from tortoise.contrib.pydantic import pydantic_model_creator
from src.Mysql.commentSql import Comment


class CommentBase(BaseModel):
    content: str
    commentable_type: str
    commentable_id: int
    parent_id: Optional[int] = None
    mention_ids: Optional[List[int]] = None
    images: Optional[List[str]] = None


class CommentCreate(CommentBase):
    pass


class CommentUpdate(BaseModel):
    content: Optional[str] = None


class CommentRead(CommentBase):
    id: int
    user_id: int
    likes_count: int
    replies_count: int
    is_pinned: bool
    is_deleted: bool
    status: str
    created_at: datetime
    updated_at: datetime
    mention_ids: Optional[List[int]] = None
    images: Optional[List[str]] = None
    replies: Optional[List['CommentRead']] = None  # 添加回复字段支持嵌套

    model_config = {"from_attributes": True}


class CommentTree(BaseModel):
    id: int
    user_id: int
    content: str
    likes_count: int
    replies_count: int
    created_at: datetime
    replies: List['CommentTree'] = []

    model_config = {"from_attributes": True}


class CommentStats(BaseModel):
    total_comments: int


CommentRead.model_rebuild()
CommentTree.model_rebuild()
