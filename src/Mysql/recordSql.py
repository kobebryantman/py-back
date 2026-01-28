from tortoise import models, fields


class Record(models.Model):
    id = fields.IntField(pk=True)

    user_id = fields.IntField()
    question_id = fields.IntField()

    user_answer = fields.TextField(null=True)
    correct = fields.BooleanField(default=False)
    time_used = fields.IntField(null=True)

    class Meta:
        table = "records"
