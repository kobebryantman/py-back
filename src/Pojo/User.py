from datetime import time
from typing import Optional, Any
from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    re_password: str
    role: str

class UserRead(BaseModel):
    id: int
    email: EmailStr
    username: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str  # user / admin
    is_verified: bool
    created_at: Any

    model_config = {"from_attributes": True}  # ← 必须加

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    username: Optional[str] = None
    bio: Optional[str] = None





