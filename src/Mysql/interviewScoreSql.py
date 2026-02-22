from tortoise import models, fields

class InterviewScore(models.Model):
    id = fields.IntField(pk=True)

    interview_id = fields.IntField()
    user_id = fields.IntField()

    # 可量化评分
    communication_score = fields.FloatField(null=True)
    technical_score = fields.FloatField(null=True)
    logic_score = fields.FloatField(null=True)
    emotion_score = fields.FloatField(null=True)
    video_expression_score = fields.FloatField(null=True)
    audio_clarity_score = fields.FloatField(null=True)

    # AI 面试总反馈（自然语言）
    feedback_text = fields.TextField(null=True)

    # 扩展评分
    extra = fields.JSONField(null=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "interview_scores"
