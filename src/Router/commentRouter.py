from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Request
from src.Router.userRouter import get_current_user
from src.Services.CommentService import CommentService
from src.Pojo.Comment import CommentCreate, CommentRead, CommentUpdate, CommentTree, CommentStats
from src.Mysql.userSql import User

router = APIRouter()


@router.post("/comments/", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def create_comment(
    comment_data: CommentCreate,
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """创建评论"""
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    comment = await CommentService.create_comment(
        user_id=current_user.id,
        content=comment_data.content,
        commentable_type=comment_data.commentable_type,
        commentable_id=comment_data.commentable_id,
        parent_id=comment_data.parent_id,
        mention_ids=comment_data.mention_ids,
        images=comment_data.images,
        ip_address=ip_address,
        user_agent=user_agent
    )
    return CommentRead.model_validate(comment)


@router.get("/comments/me", response_model=List[CommentRead])
async def get_my_comments(
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user)
):
    """获取我的评论"""
    comments = await CommentService.get_user_comments(current_user.id, limit, offset)
    return [CommentRead.model_validate(comment) for comment in comments]


@router.get("/comments/entity/{commentable_type}/{commentable_id}", response_model=List[CommentRead])
async def get_entity_comments(
    commentable_type: str,
    commentable_id: int,
    limit: int = 50,
    offset: int = 0
):
    """获取某个实体的评论列表"""
    comments = await CommentService.get_comments_by_entity(
        commentable_type,
        commentable_id,
        limit,
        offset
    )
    return [CommentRead.model_validate(comment) for comment in comments]


@router.get("/comments/{comment_id}/replies", response_model=List[CommentRead])
async def get_comment_replies(
    comment_id: int,
    limit: int = 20,
    offset: int = 0
):
    """获取评论的回复"""
    comments = await CommentService.get_comment_replies(comment_id, limit, offset)
    return [CommentRead.model_validate(comment) for comment in comments]


@router.get("/comments/{comment_id}/tree", response_model=CommentTree)
async def get_comment_tree(
    comment_id: int
):
    """获取评论的完整树结构"""
    tree = await CommentService.get_comment_tree(comment_id)
    if not tree:
        raise HTTPException(status_code=404, detail="Comment not found")
    return tree


@router.get("/comments/stats/{commentable_type}/{commentable_id}", response_model=CommentStats)
async def get_comment_stats(
    commentable_type: str,
    commentable_id: int
):
    """获取评论统计"""
    stats = await CommentService.get_comment_stats(commentable_type, commentable_id)
    return stats


@router.put("/comments/{comment_id}", response_model=CommentRead)
async def update_comment(
    comment_id: int,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user)
):
    """更新评论"""
    if not comment_data.content:
        raise HTTPException(status_code=400, detail="Content is required")
    
    comment = await CommentService.update_comment(comment_id, current_user.id, comment_data.content)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found or not authorized")
    return CommentRead.model_validate(comment)


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user)
):
    """删除评论（软删除）"""
    success = await CommentService.delete_comment(comment_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Comment not found or not authorized")
    return {"message": "Comment deleted successfully"}


@router.post("/comments/{comment_id}/like")
async def like_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user)
):
    """点赞评论"""
    success = await CommentService.like_comment(comment_id, current_user.id)
    if not success:
        return {"message": "Already liked"}
    return {"message": "Liked successfully"}


@router.delete("/comments/{comment_id}/like")
async def unlike_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user)
):
    """取消点赞"""
    success = await CommentService.unlike_comment(comment_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Like not found")
    return {"message": "Unliked successfully"}


@router.get("/comments/{comment_id}/liked")
async def check_liked(
    comment_id: int,
    current_user: User = Depends(get_current_user)
):
    """检查是否已点赞"""
    liked = await CommentService.is_liked_by_user(comment_id, current_user.id)
    return {"liked": liked}


@router.post("/comments/{comment_id}/pin", response_model=CommentRead)
async def pin_comment(
    comment_id: int,
    current_user: User = Depends(get_current_user)
):
    """置顶/取消置顶评论"""
    comment = await CommentService.pin_comment(comment_id, current_user.id)
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found or not authorized")
    return CommentRead.model_validate(comment)
