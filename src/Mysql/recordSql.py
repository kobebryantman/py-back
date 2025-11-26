from tortoise import models, fields


class Record(models.Model):
    id = fields.IntField(pk=True)

    user = fields.ForeignKeyField("models.User", related_name="records")
    question = fields.ForeignKeyField("models.Question", related_name="records")

    user_answer = fields.TextField(null=True)
    correct = fields.BooleanField(default=False)
    time_used = fields.IntField(null=True)

    class Meta:
        table = "records"
