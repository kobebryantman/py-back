from tortoise import models
from tortoise import fields

class UserFavoriteQuestion(models.Model):
    id = fields.IntField(pk=True)
    user_id = fields.IntField()
    question_id = fields.IntField()
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "user_favorite_question"
        unique_together = [("user_id", "question_id")]