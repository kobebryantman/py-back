from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class DifyAppType(str, Enum):
    CHAT = "chat"
    WORKFLOW = "workflow"

class DifyConversationCreate(BaseModel):
    title: str = ""
    app_type: DifyAppType = DifyAppType.CHAT
    app_id: str = ""

class DifyConversationOut(BaseModel):
    id: int
    user_id: int
    conversation_id: str
    title: str
    app_type: str
    app_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class DifyFileInfo(BaseModel):
    id: str
    name: Optional[str] = None
    size: Optional[int] = None
    mime_type: Optional[str] = None
    type: Optional[str] = None

class DifyChatRequest(BaseModel):
    query: str = Field(..., description="用户输入的问题")
    inputs: Dict[str, str] = Field(default_factory=dict, description="额外输入参数")
    response_mode: str = Field(default="streaming", description="响应模式: blocking 或 streaming")
    conversation_id: Optional[str] = Field(None, description="对话ID，多轮对话时需要")
    files: List[DifyFileInfo] = Field(default_factory=list, description="文件列表")
    api_key_id: Optional[int] = Field(None, description="Dify API Key ID")

class DifyWorkflowRequest(BaseModel):
    inputs: Dict[str, str] = Field(..., description="工作流输入参数")
    response_mode: str = Field(default="streaming", description="响应模式: blocking 或 streaming")
    workflow_id: Optional[str] = Field(None, description="工作流ID")
    timeout: int = Field(default=300, description="超时时间（秒）")
    api_key_id: Optional[int] = Field(None, description="Dify API Key ID")

class DifySSEEvent(BaseModel):
    event: str
    data: Dict[str, Any]

class DifyErrorResponse(BaseModel):
    error: str
    code: Optional[str] = None

class DifyConversationListOut(BaseModel):
    total: int
    data: List[DifyConversationOut]
