from tortoise import models, fields


class Comment(models.Model):
    """评论表 - 支持多态评论和嵌套回复"""
    id = fields.BigIntField(pk=True)
    
    # 用户关联
    user_id = fields.IntField(index=True)
    
    # 评论内容
    content = fields.TextField()
    
    # 多态关联 - 支持评论不同类型的对象
    commentable_type = fields.CharField(max_length=50, index=True)  # question, answer, interview, resume等
    commentable_id = fields.IntField(index=True)
    
    # 嵌套回复 - 支持无限层级嵌套
    parent_id = fields.BigIntField(null=True, index=True)
    root_id = fields.BigIntField(null=True, index=True)  # 根评论ID，便于查询整个评论树
    
    # 统计字段
    likes_count = fields.IntField(default=0)
    replies_count = fields.IntField(default=0)
    
    # 状态字段
    is_deleted = fields.BooleanField(default=False, index=True)  # 软删除
    is_pinned = fields.BooleanField(default=False)  # 置顶评论
    is_hidden = fields.BooleanField(default=False)  # 隐藏评论（管理员操作）
    
    # 审核字段
    status = fields.CharField(max_length=20, default="published", index=True)  # published, pending, rejected, spam
    
    # 扩展字段
    mention_ids = fields.JSONField(null=True)  # @的用户ID列表
    images = fields.JSONField(null=True)  # 评论图片URL列表
    ip_address = fields.CharField(max_length=50, null=True)  # IP地址（用于反垃圾）
    user_agent = fields.TextField(null=True)  # 用户代理
    
    # 时间字段
    created_at = fields.DatetimeField(auto_now_add=True, index=True)
    updated_at = fields.DatetimeField(auto_now=True)
    deleted_at = fields.DatetimeField(null=True)  # 软删除时间

    class Meta:
        table = "comments"
        indexes = [
            ("user_id", "created_at"),
            ("commentable_type", "commentable_id", "created_at"),
            ("parent_id", "created_at"),
            ("root_id", "created_at"),
            ("status", "created_at"),
            ("is_deleted", "created_at"),
        ]
        # 复合索引优化查询性能
        unique_together = []  # 如果需要唯一约束可以添加

    def __str__(self):
        return f"Comment {self.id} by user {self.user_id}"
