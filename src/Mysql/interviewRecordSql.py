from tortoise import models, fields

class InterviewRecord(models.Model):
    id = fields.IntField(pk=True)

    # 面试所属用户
    user_id = fields.IntField()
    # 可选岗位
    job_id = fields.CharField(max_length=100, null=True)
    start_time = fields.DatetimeField(null=True)
    end_time = fields.DatetimeField(null=True)
    conversation = fields.CharField(max_length=255, null=True)
    # 总得分
    total_score = fields.FloatField(null=True)

    status = fields.CharField(max_length=20, default="completed")

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "interview_records"
