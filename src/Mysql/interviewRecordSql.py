from tortoise import models, fields


class InterviewRecord(models.Model):
    id = fields.IntField(pk=True)

    # 面试所属用户
    user = fields.ForeignKeyField("models.User", related_name="interview_records")
    # 可选岗位
    job_id = fields.IntField(null=True)
    start_time = fields.DatetimeField(null=True)
    end_time = fields.DatetimeField(null=True)
    # 核心：多轮对话 JSON
    # conversation = [
    #   { round, question, answer_text, audio_emotion, video_emotion, scores... }
    # ]
    conversation = fields.JSONField()
    # AI 面试总反馈（自然语言）
    feedback_text = fields.TextField(null=True)
    # 总得分
    total_score = fields.FloatField(null=True)

    status = fields.CharField(max_length=20, default="completed")

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "interview_records"
