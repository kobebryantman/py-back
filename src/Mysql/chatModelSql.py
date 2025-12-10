from enum import Enum

from tortoise import models, fields

class ChatSession(models.Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField(
        "models.User", related_name="chat_sessions",
        on_delete=fields.CASCADE, db_constraint=True
    )
    title = fields.CharField(max_length=255, default="")
    model_name = fields.CharField(max_length=50, default="gpt-3.5-turbo")
    temperature = fields.DecimalField(max_digits=3, decimal_places=2, default=0.7)
    top_p = fields.DecimalField(max_digits=3, decimal_places=2, default=1.0)
    max_tokens = fields.IntField(default=2048)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "chat_session"

    class Config:
        from_attributes = True

# 定义枚举类
class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"

class ChatMessage(models.Model):
    id = fields.IntField(pk=True)
    session = fields.ForeignKeyField(
        "models.ChatSession", related_name="messages",
        on_delete=fields.CASCADE, db_constraint=True
    )
    # 使用枚举类而不是列表
    role = fields.CharEnumField(
        enum_type=MessageRole,  # 这里改为枚举类
        default=MessageRole.USER,  # 默认值也改为枚举值
        max_length=10
    )
    content = fields.JSONField()
    token_in = fields.IntField(default=0)
    token_out = fields.IntField(default=0)
    finish_reason = fields.CharField(max_length=20, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "chat_message"



