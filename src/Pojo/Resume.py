from typing import Optional
from pydantic import BaseModel
from datetime import datetime

# 简历数据模型
class ResumeCreate(BaseModel):
    resume_name: Optional[str] = "我的简历"
    template_id: Optional[int] = None
    resume_data: str  # JSON格式的简历信息
    is_default: Optional[bool] = False

class ResumeUpdate(BaseModel):
    resume_name: Optional[str] = None
    template_id: Optional[int] = None
    resume_data: Optional[str] = None
    is_default: Optional[bool] = None

class ResumeRead(BaseModel):
    id: int
    user_id: int
    template_id: Optional[int]
    resume_name: str
    resume_data: str
    created_at: datetime
    updated_at: datetime
    is_default: bool

    model_config = {"from_attributes": True}

# 简历模板数据模型
class ResumeTemplateCreate(BaseModel):
    template_name: str
    img_url: str
    template_url: Optional[str] = None

class ResumeTemplateUpdate(BaseModel):
    template_name: Optional[str] = None
    img_url: Optional[str] = None
    template_url: Optional[str] = None
    is_active: Optional[bool] = None

class ResumeTemplateRead(BaseModel):
    id: int
    template_name: str
    img_url: str
    template_url: Optional[str]
    created_at: datetime
    updated_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}
