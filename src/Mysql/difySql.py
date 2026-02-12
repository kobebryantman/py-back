from enum import Enum
from tortoise import models, fields

class DifyAppType(str, Enum):
    CHAT = "chat"
    WORKFLOW = "workflow"

class DifyApiKey(models.Model):
    id = fields.IntField(pk=True)
    api_key = fields.CharField(max_length=255, unique=True, index=True)
    description = fields.CharField(max_length=255, default="")
    app_type = fields.CharEnumField(enum_type=DifyAppType, default=DifyAppType.CHAT, max_length=20)
    is_active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "dify_api_key"
        indexes = [
            ("api_key",),
            ("app_type",),
            ("is_active",),
        ]

    class Config:
        from_attributes = True

class DifyConversation(models.Model):
    id = fields.IntField(pk=True)
    user_id = fields.IntField()
    conversation_id = fields.CharField(max_length=255, unique=True, index=True)
    title = fields.CharField(max_length=255, default="")
    app_type = fields.CharEnumField(enum_type=DifyAppType, default=DifyAppType.CHAT, max_length=20)
    app_id = fields.CharField(max_length=255, default="")
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "dify_conversation"
        indexes = [
            ("user_id",),
            ("conversation_id",),
            ("user_id", "app_type"),
        ]

    class Config:
        from_attributes = True
