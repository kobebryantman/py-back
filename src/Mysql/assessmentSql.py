from tortoise import models, fields


class Assessment(models.Model):
    """评估表"""
    id = fields.IntField(pk=True)
    user_id = fields.IntField()
    assessment_type = fields.CharField(max_length=50, index=True)  # quiz, interview, exercise
    related_id = fields.IntField(null=True)
    status = fields.CharField(max_length=20, default="completed")
    assessment_data = fields.JSONField()
    started_at = fields.DatetimeField(auto_now_add=True)
    completed_at = fields.DatetimeField(null=True)

    class Meta:
        table = "assessments"
        indexes = [
            ("user_id", "assessment_type"),
            ("user_id", "status"),
        ]

    def __str__(self):
        return f"Assessment {self.id}"
