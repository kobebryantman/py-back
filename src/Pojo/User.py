from datetime import time
from typing import Optional, Any
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    re_password: str
    role: str


class UserCreateWithEnterprise(BaseModel):
    """企业注册时同时包含用户和企业信息"""
    username: str
    email: EmailStr
    password: str
    re_password: str
    role: str
    # 企业信息
    company_name: Optional[str] = None
    company_size: Optional[str] = None
    industry: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None


class UserRead(BaseModel):
    id: int
    email: EmailStr
    username: Optional[str] = None
    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str  # user / admin / interviewer
    is_verified: bool
    phone: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    preferences: Optional[Any] = None
    created_at: Any

    model_config = {"from_attributes": True}  # ← 必须加


class UserReadWithEnterprise(BaseModel):
    """包含企业信息的用户读取"""
    id: int
    email: EmailStr
    username: Optional[str] = None
    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    is_verified: bool
    phone: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    preferences: Optional[Any] = None
    created_at: Any
    # 企业信息
    enterprise: Optional[dict] = None

    model_config = {"from_attributes": True}


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    username: Optional[str] = None
    full_name: Optional[str] = None
    bio: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    preferences: Optional[Any] = None





