from tortoise import models, fields


class ActivityLog(models.Model):
    """活动日志表"""
    id = fields.IntField(pk=True)
    user_id = fields.IntField()
    activity_type = fields.CharField(max_length=50, index=True)  # login, logout, submit_answer, start_interview, finish_interview, post_comment, receive_message
    activity_time = fields.DatetimeField(auto_now_add=True, index=True)
    ip_address = fields.CharField(max_length=50, null=True)
    user_agent = fields.TextField(null=True)
    metadata = fields.JSONField(null=True)

    class Meta:
        table = "activity_logs"
        indexes = [
            ("user_id", "activity_type"),
            ("user_id", "activity_time"),
        ]

    def __str__(self):
        return f"ActivityLog {self.id}"
