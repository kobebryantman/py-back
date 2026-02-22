from tortoise import models, fields

class ResumeTemplate(models.Model):
    id = fields.IntField(pk=True)
    template_name = fields.CharField(max_length=100)
    img_url = fields.CharField(max_length=255)
    template_url = fields.CharField(max_length=500, null=True) # 远程Vue组件URL
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    is_active = fields.BooleanField(default=True)

    class Meta:
        table = "resume_templates"
