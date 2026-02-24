from tortoise import models, fields

class Post(models.Model):
    """帖子表"""
    id = fields.IntField(pk=True)
    user_id = fields.IntField(index=True)  # 作者ID
    content = fields.TextField()  # 内容
    category = fields.CharField(max_length=50, null=True, default="general") # 分类
    views_count = fields.IntField(default=0)  # 浏览量
    likes_count = fields.IntField(default=0)  # 点赞数
    comments_count = fields.IntField(default=0)  # 评论数
    is_pinned = fields.BooleanField(default=False)  # 置顶
    is_deleted = fields.BooleanField(default=False)  # 软删除
    
    # 新增字段
    images = fields.JSONField(null=True)  # 图片URL列表
    
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "community_posts"
        indexes = [
            ("user_id", "created_at"),
            ("category", "created_at"),
        ]

    def __str__(self):
        return self.content[:30]

class UserFollowedTopic(models.Model):
    """用户关注话题表"""
    id = fields.IntField(pk=True)
    user_id = fields.IntField(index=True)
    topic_title = fields.CharField(max_length=255, index=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "user_followed_topics"
        unique_together = (("user_id", "topic_title"),)
