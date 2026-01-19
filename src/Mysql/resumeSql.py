from tortoise import models, fields
from datetime import datetime

class Resume(models.Model):
    id = fields.IntField(pk=True)
    user_id = fields.IntField(index=True)
    template_id = fields.IntField(index=True, null=True)
    resume_name = fields.CharField(max_length=100, default="我的简历")
    resume_data = fields.TextField()  # JSON格式的简历信息
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    is_default = fields.BooleanField(default=False)

    class Meta:
        table = "resumes"
        indexes = [
            ("user_id",)
        ]
