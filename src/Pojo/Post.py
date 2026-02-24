from typing import Optional, List, Any
from pydantic import BaseModel
from datetime import datetime

class PostCreate(BaseModel):
    content: str
    category: Optional[str] = "general"
    images: Optional[List[str]] = None

class PostRead(BaseModel):
    id: int
    user_id: int
    content: str
    category: Optional[str]
    views_count: int
    likes_count: int
    comments_count: int
    is_pinned: bool
    images: Optional[List[str]] = None
    created_at: datetime
    updated_at: datetime
    author_name: Optional[str] = None
    author_avatar: Optional[str] = None
    topics: Optional[List[str]] = None

    class Config:
        from_attributes = True

class PostUpdate(BaseModel):
    content: Optional[str] = None
    category: Optional[str] = None
    images: Optional[List[str]] = None

class TopicRead(BaseModel):
    title: str
    heat: int
    posts_count: int

class TopicStats(BaseModel):
    posts: int
    views: int

class RelatedPostRead(BaseModel):
    id: int
    title: str
