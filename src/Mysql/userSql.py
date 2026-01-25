from tortoise import models, fields

class User(models.Model):
    """用户表"""
    id = fields.IntField(pk=True)
    email = fields.CharField(max_length=200, unique=True)
    hashed_password = fields.CharField(max_length=200)
    role = fields.CharField(max_length=20, default="user")
    is_verified = fields.BooleanField(default=False)
    username = fields.CharField(max_length=100, unique=True, null=True) # 用户名
    full_name = fields.CharField(max_length=200, null=True) # 显示名称
    avatar_url = fields.CharField(max_length=500, null=True) # 头像URL
    bio = fields.TextField(null=True) # 个人简介
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "users"

    def __str__(self):
        return self.username or self.email