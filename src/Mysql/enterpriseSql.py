from tortoise import models, fields


class Enterprise(models.Model):
    """企业信息表"""
    id = fields.IntField(pk=True)
    user = fields.OneToOneField("models.User", on_delete=fields.CASCADE)  # 外键关联 User
    company_name = fields.CharField(max_length=200, null=True)  # 公司名称
    company_size = fields.CharField(max_length=50, null=True)  # 公司规模，如 "50-200人"
    industry = fields.CharField(max_length=100, null=True)  # 行业领域
    verified = fields.BooleanField(default=False)  # 是否已认证
    contact_email = fields.CharField(max_length=200, null=True)  # 联系人邮箱
    contact_phone = fields.CharField(max_length=50, null=True)  # 联系电话
    description = fields.TextField(null=True)  # 公司简介
    logo_url = fields.CharField(max_length=500, null=True)  # 公司 Logo
    website = fields.CharField(max_length=500, null=True)  # 公司官网
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "enterprises"

    def __str__(self):
        return self.company_name or f"Enterprise {self.id}"
