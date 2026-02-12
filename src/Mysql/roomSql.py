from tortoise import models, fields
from enum import Enum
import random

# 房间状态
class RoomStatus(str, Enum):
    WAITING = "waiting"      # 等待中，房主已创建，等待其他人加入
    ACTIVE = "active"        # 进行中，面试正在进行
    ENDED = "ended"          # 已结束
# 房间类型
class RoomType(str, Enum):
    INTERVIEW = "interview"  # 面试房间
    MEETING = "meeting"      # 会议房间
# 房间表 - 两人面试模式
class Room(models.Model):
    id = fields.IntField(pk=True)
    room_id = fields.CharField(max_length=10, unique=True, index=True)
    title = fields.CharField(max_length=200, null=True)
    description = fields.TextField(null=True)
    host_id = fields.IntField(index=True) # 面试官信息（房主）
    room_type = fields.CharField(max_length=20, default=RoomType.INTERVIEW.value) # 房间类型:固定两人模式
    max_participants = fields.IntField(default=2)  # 固定2人：面试官 + 面试者
    status = fields.CharField(max_length=20, default=RoomStatus.WAITING.value) # 房间状态
    # 时间记录
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    started_at = fields.DatetimeField(null=True)
    ended_at = fields.DatetimeField(null=True)
    password = fields.CharField(max_length=100, null=True) # 密码保护（可选）
    # 屏幕共享状态
    screen_sharer_id = fields.IntField(null=True)  # 当前正在屏幕共享的用户ID
    screen_share_started_at = fields.DatetimeField(null=True) # 屏幕共享开始时间
    # Mediasoup 相关
    mediasoup_room_id = fields.CharField(max_length=100, null=True) # Mediasoup房间ID

    class Meta:
        table = "rooms"
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"Room({self.room_id}) - {self.title or 'Interview Room'}"
    # 生成唯一的房间ID
    @classmethod
    async def generate_unique_room_id(cls, length: int = 6) -> str:
        """使用大写字母和数字，排除易混淆字符（0, O, 1, I, L）"""
        # 排除易混淆的字符：0, O, 1, I, L
        chars = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
        max_attempts = 10
        for _ in range(max_attempts):
            room_id = ''.join(random.choices(chars, k=length))
            existing = await cls.filter(room_id=room_id).first()  # 检查是否已存在
            if not existing:
                return room_id
        # 如果6位重复太多，尝试8位
        for _ in range(max_attempts):
            room_id = ''.join(random.choices(chars, k=8))
            existing = await cls.filter(room_id=room_id).first()
            if not existing:
                return room_id
        raise Exception("无法生成唯一房间ID，请稍后重试")


class ParticipantRole(str, Enum):
    """参与者角色 - 面试场景"""
    INTERVIEWER = "interviewer"    # 面试官
    INTERVIEWEE = "interviewee"    # 面试者

class RoomParticipant(models.Model):
    """房间参与者表 - 两人面试模式"""
    id = fields.IntField(pk=True)
    room = fields.ForeignKeyField("models.Room", related_name="participants", on_delete=fields.CASCADE)
    user_id = fields.IntField(index=True)
    
    # 面试角色：面试官 或 面试者
    role = fields.CharField(max_length=20, default=ParticipantRole.INTERVIEWEE.value)
    
    # 参与者状态
    is_online = fields.BooleanField(default=True)
    joined_at = fields.DatetimeField(auto_now_add=True)
    left_at = fields.DatetimeField(null=True)
    
    # 屏幕共享状态
    is_screen_sharing = fields.BooleanField(default=False)  # 是否正在屏幕共享
    screen_producer_id = fields.CharField(max_length=100, null=True)  # 屏幕共享 producer ID
    
    # Mediasoup 相关
    peer_id = fields.CharField(max_length=100, null=True)
    
    # 媒体状态
    has_camera = fields.BooleanField(default=False)
    has_microphone = fields.BooleanField(default=False)
    
    class Meta:
        table = "room_participants"
        unique_together = ("room", "user_id")
        ordering = ["-joined_at"]
    
    def __str__(self):
        return f"Participant(user={self.user_id}, role={self.role})"


class RoomMessage(models.Model):
    """房间消息表（用于房间内的聊天消息）"""
    id = fields.IntField(pk=True)
    room = fields.ForeignKeyField("models.Room", related_name="messages", on_delete=fields.CASCADE)
    user_id = fields.IntField()  # 发送者ID
    content = fields.TextField()  # 消息内容
    message_type = fields.CharField(max_length=20, default="text")  # text, system, file
    created_at = fields.DatetimeField(auto_now_add=True)
    
    class Meta:
        table = "room_messages"
        ordering = ["created_at"]
