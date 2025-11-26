from tortoise import models, fields

class Question(models.Model):
    id = fields.IntField(pk=True)
    title = fields.CharField(max_length=200)
    description = fields.TextField()
    difficulty = fields.CharField(max_length=20)  # easy/medium/hard
    category = fields.CharField(max_length=100)
    tags = fields.CharField(max_length=200, null=True)  # 逗号分隔

    class Meta:
        table = "questions"
