from tortoise import models, fields

class InterviewScore(models.Model):
    id = fields.IntField(pk=True)

    interview = fields.ForeignKeyField(
        "models.InterviewRecord",
        related_name="scores",
        on_delete=fields.CASCADE
    )

    user = fields.ForeignKeyField("models.User", related_name="interview_scores")

    # 可量化评分
    communication_score = fields.FloatField(null=True)
    technical_score = fields.FloatField(null=True)
    logic_score = fields.FloatField(null=True)
    emotion_score = fields.FloatField(null=True)
    video_expression_score = fields.FloatField(null=True)
    audio_clarity_score = fields.FloatField(null=True)

    # 扩展评分
    extra = fields.JSONField(null=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "interview_scores"
