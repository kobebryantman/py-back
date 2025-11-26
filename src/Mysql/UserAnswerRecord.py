from tortoise.models import Model
from tortoise import fields
from tortoise.validators import MinValueValidator, MaxValueValidator


class UserAnswerRecord(Model):
    """用户做题记录（含成绩、答案、耗时）"""
    id = fields.BigIntField(pk=True)
    user = fields.ForeignKeyField(
        "models.User",
        related_name="answer_records",
        on_delete=fields.CASCADE,
        to_field="id"
    )
    question = fields.ForeignKeyField(
        "models.Question",
        related_name="answer_records",
        on_delete=fields.CASCADE,
        to_field="id"
    )
    score = fields.IntField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    answer_text = fields.TextField()  # 用户原始答案
    is_correct = fields.BooleanField()
    duration_ms = fields.IntField(null=True)  # 可空
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "user_answer_record"
        indexes = [
            ("user_id", "created_at"),  # 用户时间序
            ("question_id", "created_at")  # 题目时间序
        ]