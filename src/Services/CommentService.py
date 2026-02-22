from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from src.Mysql.commentSql import Comment
from src.Mysql.commentLikeSql import CommentLike


class CommentService:
    @staticmethod
    async def create_comment(
        user_id: int,
        content: str,
        commentable_type: str,
        commentable_id: int,
        parent_id: Optional[int] = None,
        mention_ids: Optional[List[int]] = None,
        images: Optional[List[str]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Comment:
        """创建评论"""
        root_id = None
        if parent_id:
            parent_comment = await Comment.get_or_none(id=parent_id)
            if parent_comment:
                root_id = parent_comment.root_id if parent_comment.root_id else parent_comment.id
                # 增加父评论的回复数
                await Comment.filter(id=parent_id).update(
                    replies_count=parent_comment.replies_count + 1
                )
                if root_id and root_id != parent_id:
                    await Comment.filter(id=root_id).update(
                        replies_count=parent_comment.replies_count + 1
                    )
        
        comment = await Comment.create(
            user_id=user_id,
            content=content,
            commentable_type=commentable_type,
            commentable_id=commentable_id,
            parent_id=parent_id,
            root_id=root_id,
            mention_ids=mention_ids,
            images=images,
            ip_address=ip_address,
            user_agent=user_agent
        )
        return comment

    @staticmethod
    async def get_user_comments(user_id: int, limit: int = 100, offset: int = 0) -> List[Comment]:
        """获取用户的评论列表"""
        return await Comment.filter(
            user_id=user_id,
            is_deleted=False
        ).order_by("-created_at").offset(offset).limit(limit)

    @staticmethod
    async def get_comments_by_entity(
        commentable_type: str, 
        commentable_id: int,
        limit: int = 50,
        offset: int = 0
    ) -> List[Comment]:
        """获取某个实体的评论，并带上回复"""
        comments = await Comment.filter(
            commentable_type=commentable_type,
            commentable_id=commentable_id,
            parent_id=None,
            is_deleted=False,
            status="published"
        ).order_by("-is_pinned", "-created_at").offset(offset).limit(limit)
        
        # 为每个评论加载回复 (这里可以优化为批量查询，但为了简单先循环)
        for comment in comments:
            replies = await Comment.filter(
                parent_id=comment.id,
                is_deleted=False,
                status="published"
            ).order_by("created_at").all()
            
            # 手动将replies挂载到comment对象上 (注意：Pydantic模型需要对应字段)
            # 由于Tortoise对象是动态的，我们可以直接赋值，但Pydantic转换时需要确保字段存在
            # 更好的做法可能是返回字典列表或使用Tortoise的prefetch
            comment.replies = replies
            
        return comments

    @staticmethod
    async def get_comment_replies(comment_id: int, limit: int = 20, offset: int = 0) -> List[Comment]:
        """获取评论的回复"""
        return await Comment.filter(
            parent_id=comment_id,
            is_deleted=False,
            status="published"
        ).order_by("created_at").offset(offset).limit(limit)

    @staticmethod
    async def get_comment_tree(comment_id: int) -> Dict[str, Any]:
        """获取评论的完整树结构"""
        comment = await Comment.get_or_none(id=comment_id, is_deleted=False)
        if not comment:
            return None
        
        async def build_tree(parent_id: int) -> List[Dict]:
            replies = await Comment.filter(
                parent_id=parent_id,
                is_deleted=False,
                status="published"
            ).order_by("created_at")
            
            result = []
            for reply in replies:
                reply_dict = {
                    "id": reply.id,
                    "user_id": reply.user_id,
                    "content": reply.content,
                    "likes_count": reply.likes_count,
                    "replies_count": reply.replies_count,
                    "created_at": reply.created_at.isoformat(),
                    "replies": await build_tree(reply.id)
                }
                result.append(reply_dict)
            return result
        
        return {
            "id": comment.id,
            "user_id": comment.user_id,
            "content": comment.content,
            "likes_count": comment.likes_count,
            "replies_count": comment.replies_count,
            "created_at": comment.created_at.isoformat(),
            "replies": await build_tree(comment.id)
        }

    @staticmethod
    async def update_comment(comment_id: int, user_id: int, content: str) -> Optional[Comment]:
        """更新评论"""
        comment = await Comment.get_or_none(id=comment_id, user_id=user_id, is_deleted=False)
        if comment:
            comment.content = content
            await comment.save()
        return comment

    @staticmethod
    async def delete_comment(comment_id: int, user_id: int) -> bool:
        """软删除评论"""
        comment = await Comment.get_or_none(id=comment_id, user_id=user_id, is_deleted=False)
        if comment:
            comment.is_deleted = True
            comment.deleted_at = datetime.now(timezone.utc)
            await comment.save()
            return True
        return False

    @staticmethod
    async def like_comment(comment_id: int, user_id: int) -> bool:
        """点赞评论"""
        existing_like = await CommentLike.get_or_none(
            user_id=user_id,
            comment_id=comment_id
        )
        if existing_like:
            return False  # 已经点赞
        
        await CommentLike.create(user_id=user_id, comment_id=comment_id)
        await Comment.filter(id=comment_id).update(
            likes_count=Comment.likes_count + 1
        )
        return True

    @staticmethod
    async def unlike_comment(comment_id: int, user_id: int) -> bool:
        """取消点赞"""
        like = await CommentLike.get_or_none(
            user_id=user_id,
            comment_id=comment_id
        )
        if like:
            await like.delete()
            await Comment.filter(id=comment_id).update(
                likes_count=Comment.likes_count - 1
            )
            return True
        return False

    @staticmethod
    async def is_liked_by_user(comment_id: int, user_id: int) -> bool:
        """检查用户是否点赞了评论"""
        like = await CommentLike.get_or_none(
            user_id=user_id,
            comment_id=comment_id
        )
        return like is not None

    @staticmethod
    async def pin_comment(comment_id: int, user_id: int) -> Optional[Comment]:
        """置顶评论"""
        comment = await Comment.get_or_none(id=comment_id, user_id=user_id, is_deleted=False)
        if comment:
            comment.is_pinned = not comment.is_pinned
            await comment.save()
        return comment

    @staticmethod
    async def get_comment_stats(commentable_type: str, commentable_id: int) -> Dict[str, int]:
        """获取评论统计"""
        total = await Comment.filter(
            commentable_type=commentable_type,
            commentable_id=commentable_id,
            is_deleted=False
        ).count()
        
        return {
            "total_comments": total
        }
