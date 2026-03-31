from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime


class EnterpriseCreate(BaseModel):
    """创建企业信息"""
    company_name: Optional[str] = None
    company_size: Optional[str] = None  # 如 "50-200人"
    industry: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    website: Optional[str] = None


class EnterpriseUpdate(BaseModel):
    """更新企业信息"""
    company_name: Optional[str] = None
    company_size: Optional[str] = None
    industry: Optional[str] = None
    verified: Optional[bool] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    website: Optional[str] = None


class EnterpriseRead(BaseModel):
    """读取企业信息"""
    id: int
    user_id: int
    company_name: Optional[str] = None
    company_size: Optional[str] = None
    industry: Optional[str] = None
    verified: bool = False
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    website: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @field_validator("created_at", "updated_at", mode="before")
    @classmethod
    def parse_datetime(cls, v):
        if isinstance(v, datetime):
            return v.isoformat()
        return v

    model_config = {"from_attributes": True}
