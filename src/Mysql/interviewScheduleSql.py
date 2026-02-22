from tortoise import models, fields
from enum import Enum

class InterviewScheduleStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class InterviewSchedule(models.Model):
    id = fields.IntField(pk=True)
    interviewer_id = fields.IntField(index=True)  # 面试官ID
    interviewee_id = fields.IntField(null=True)   # 面试者ID (系统用户)
    
    # 候选人信息 (冗余或外部)
    candidate_name = fields.CharField(max_length=100)
    candidate_phone = fields.CharField(max_length=20, null=True)
    
    # 职位信息
    position = fields.CharField(max_length=100)
    
    # 时间
    start_time = fields.DatetimeField()
    duration = fields.IntField(default=60) # 分钟
    
    # 状态
    status = fields.CharField(max_length=20, default=InterviewScheduleStatus.SCHEDULED.value)
    
    # 关联房间
    room_id = fields.CharField(max_length=20, null=True) # 冗余 Room ID，方便查询
    
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    
    class Meta:
        table = "interview_schedules"
        ordering = ["start_time"]
