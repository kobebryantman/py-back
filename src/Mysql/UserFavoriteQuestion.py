from tortoise import models
from tortoise import fields

class UserFavoriteQuestion(models.Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField(
        "models.User",
        related_name="favorites",
        on_delete=fields.CASCADE,
        to_field="id"
        # 默认就是 INT，无需额外声明
    )
    question = fields.ForeignKeyField(
        "models.Question",
        related_name="favorited_by",
        on_delete=fields.CASCADE,
        to_field="id"
    )
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "user_favorite_question"
        unique_together = [("user", "question")]