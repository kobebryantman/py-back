from tortoise import models, fields
from datetime import datetime

class ResumeTemplate(models.Model):
    id = fields.IntField(pk=True)
    template_name = fields.CharField(max_length=100)
    img_url = fields.CharField(max_length=255)
    vue_code = fields.TextField()  # 字符串化的Vue代码
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    is_active = fields.BooleanField(default=True)

    class Meta:
        table = "resume_templates"
