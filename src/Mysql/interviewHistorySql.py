from tortoise import models, fields

class InterviewHistory(models.Model):
    id = fields.IntField(pk=True)
    schedule_id = fields.IntField(index=True, null=True) # 关联日程
    
    # 双重身份
    interviewer_id = fields.IntField(index=True)
    interviewee_id = fields.IntField(index=True, null=True)
    
    # 面试者视角字段 (职位信息)
    position_title = fields.CharField(max_length=100, null=True)
    position_desc = fields.TextField(null=True)
    company_name = fields.CharField(max_length=100, null=True)
    
    # 面试官视角字段 (候选人信息 + 评价)
    candidate_name = fields.CharField(max_length=100, null=True)
    candidate_resume_url = fields.CharField(max_length=500, null=True)
    
    # 评价结果
    score = fields.FloatField(null=True)
    evaluation_tags = fields.JSONField(default=list) # ["逻辑清晰", "技术强"]
    comments = fields.TextField(null=True) # 评语
    result = fields.CharField(max_length=20, null=True) # pass, reject, pending
    
    # 时间记录
    start_time = fields.DatetimeField(null=True)
    end_time = fields.DatetimeField(null=True)
    
    created_at = fields.DatetimeField(auto_now_add=True)
    
    class Meta:
        table = "interview_histories"
        ordering = ["-created_at"]
