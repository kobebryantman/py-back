from tortoise import models, fields

class User(models.Model):
    id = fields.IntField(pk=True)
    email = fields.CharField(max_length=200, unique=True)
    hashed_password = fields.CharField(max_length=200)
    role = fields.CharField(max_length=20, default="user")
    is_verified = fields.BooleanField(default=False)

    class Meta:
        table = "users"
