from tortoise import models, fields


class Message(models.Model):
    """消息表"""
    id = fields.IntField(pk=True)
    sender_id = fields.IntField(null=True)
    receiver_id = fields.IntField()
    message_type = fields.CharField(max_length=50)
    subject = fields.CharField(max_length=255, null=True)
    content = fields.TextField()
    is_read = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "messages"
        indexes = [
            ("receiver_id", "is_read"),
            ("receiver_id", "message_type"),
        ]

    def __str__(self):
        return f"Message {self.id}"
