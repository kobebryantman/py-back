from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum

class RoomStatus(str, Enum):
    """房间状态"""
    WAITING = "waiting"
    ACTIVE = "active"
    ENDED = "ended"

class RoomType(str, Enum):
    """房间类型"""
    INTERVIEW = "interview"
    MEETING = "meeting"

class ParticipantRole(str, Enum):
    """参与者角色"""
    INTERVIEWER = "interviewer"  # 面试官
    INTERVIEWEE = "interviewee"  # 面试者

# ==================== 请求模型 ====================

class RoomCreateRequest(BaseModel):
    """创建房间请求 - 面试官创建"""
    title: Optional[str] = Field(None, max_length=200, description="房间标题")
    description: Optional[str] = Field(None, description="房间描述")
    password: Optional[str] = Field(None, max_length=20, description="房间密码（可选）")

class RoomJoinRequest(BaseModel):
    """加入房间请求 - 面试者加入"""
    room_id: str = Field(..., min_length=6, max_length=10, description="房间号")
    password: Optional[str] = Field(None, description="房间密码（如果是密码房）")
    role: ParticipantRole = Field(default=ParticipantRole.INTERVIEWEE, description="加入角色")

class RoomUpdateRequest(BaseModel):
    """更新房间请求"""
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    status: Optional[RoomStatus] = None

class ScreenShareRequest(BaseModel):
    """屏幕共享请求"""
    action: str = Field(..., description="start 或 stop")
    producer_id: Optional[str] = Field(None, description="屏幕共享 producer ID")

# ==================== 响应模型 ====================

class RoomParticipantInfo(BaseModel):
    """房间参与者信息"""
    user_id: int
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    role: ParticipantRole = ParticipantRole.INTERVIEWEE
    is_online: bool = True
    joined_at: datetime
    peer_id: Optional[str] = None
    is_screen_sharing: bool = False
    has_camera: bool = False
    has_microphone: bool = False

class RoomInfo(BaseModel):
    """房间基本信息"""
    id: int
    room_id: str
    title: Optional[str]
    description: Optional[str]
    host_id: int
    host_name: Optional[str] = None
    host_avatar: Optional[str] = None
    room_type: RoomType
    max_participants: int
    status: RoomStatus
    current_participants: int = 0
    has_password: bool = False
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    # 屏幕共享状态
    screen_sharer_id: Optional[int] = None
    screen_share_started_at: Optional[datetime] = None
    is_screen_sharing: bool = False
    
    model_config = {"from_attributes": True}

class RoomDetail(RoomInfo):
    """房间详细信息（包含参与者列表）"""
    participants: List[RoomParticipantInfo] = []
    is_host: bool = False  # 当前用户是否是面试官
    is_interviewer: bool = False  # 当前用户是否是面试官
    is_interviewee: bool = False  # 当前用户是否是面试者
    my_role: Optional[ParticipantRole] = None

class RoomCreateResponse(BaseModel):
    """创建房间响应"""
    success: bool
    message: str
    data: Optional[RoomDetail] = None

class RoomJoinResponse(BaseModel):
    """加入房间响应"""
    success: bool
    message: str
    data: Optional[RoomDetail] = None

class RoomListResponse(BaseModel):
    """房间列表响应"""
    success: bool
    message: str
    data: List[RoomInfo] = []
    total: int = 0

class RoomVerifyResponse(BaseModel):
    """验证房间响应（用于Mediasoup连接前验证）"""
    valid: bool
    room_id: Optional[str] = None
    mediasoup_room_id: Optional[str] = None
    message: str = ""
    max_participants: int = 2
    current_participants: int = 0
    my_role: Optional[ParticipantRole] = None

class ScreenShareResponse(BaseModel):
    """屏幕共享响应"""
    success: bool
    message: str
    is_sharing: bool = False
    screen_sharer_id: Optional[int] = None
    screen_sharer_name: Optional[str] = None
