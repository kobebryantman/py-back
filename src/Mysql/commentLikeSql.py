from tortoise import models, fields


class CommentLike(models.Model):
    """评论点赞表 - 记录用户对评论的点赞"""
    id = fields.BigIntField(pk=True)
    
    # 用户和评论关联
    user_id = fields.IntField(index=True)
    comment_id = fields.BigIntField(index=True)
    
    # 时间字段
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "comment_likes"
        unique_together = [("user_id", "comment_id")]  # 防止重复点赞
        indexes = [
            ("user_id", "created_at"),
            ("comment_id", "created_at"),
        ]

    def __str__(self):
        return f"CommentLike by user {self.user_id} on comment {self.comment_id}"