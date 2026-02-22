from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import List, Optional
from src.Mysql.postSql import Post
from src.Mysql.userSql import User
from src.Pojo.Post import PostCreate, PostRead, PostUpdate
from src.Utils.jwt import get_current_user

router = APIRouter()

@router.post("/posts/", response_model=PostRead)
async def create_post(post: PostCreate, current_user = Depends(get_current_user)):
    """创建帖子"""
    new_post = await Post.create(
        user_id=current_user.id,
        content=post.content,
        category=post.category,
        images=post.images
    )
    
    response = PostRead.model_validate(new_post)
    response.author_name = current_user.username or current_user.email
    response.author_avatar = current_user.avatar_url
    return response

@router.get("/posts/", response_model=List[PostRead])
async def list_posts(
    skip: int = 0, 
    limit: int = 10, 
    category: Optional[str] = None,
    sort_by: Optional[str] = "newest"
):
    """获取帖子列表"""
    query = Post.filter(is_deleted=False)
    if category and category != "all":
        query = query.filter(category=category)
    
    if sort_by == "popular":
        # 按热度排序：置顶优先，然后按浏览量和点赞数倒序
        query = query.order_by("-is_pinned", "-views_count", "-likes_count", "-created_at")
    else:
        # 默认按时间排序：置顶优先，然后按创建时间倒序
        query = query.order_by("-is_pinned", "-created_at")
    
    posts = await query.offset(skip).limit(limit)
    
    # 简单填充用户信息 (实际生产中建议优化查询)
    user_ids = list(set([p.user_id for p in posts]))
    users = await User.filter(id__in=user_ids).all()
    user_map = {u.id: u for u in users}
    
    results = []
    for p in posts:
        pd = PostRead.model_validate(p)
        if p.user_id in user_map:
            u = user_map[p.user_id]
            pd.author_name = u.username or u.email
            pd.author_avatar = u.avatar_url
        results.append(pd)
        
    return results

@router.get("/posts/{post_id}", response_model=PostRead)
async def get_post(post_id: int):
    """获取帖子详情"""
    post = await Post.get_or_none(id=post_id, is_deleted=False)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    # 增加浏览量
    post.views_count += 1
    await post.save(update_fields=["views_count"])
    
    pd = PostRead.model_validate(post)
    user = await User.get_or_none(id=post.user_id)
    if user:
        pd.author_name = user.username or user.email
        pd.author_avatar = user.avatar_url
    return pd

@router.put("/posts/{post_id}", response_model=PostRead)
async def update_post(
    post_id: int, 
    post_update: PostUpdate, 
    current_user = Depends(get_current_user)
):
    """更新帖子"""
    post = await Post.get_or_none(id=post_id, is_deleted=False)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    if post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Permission denied")
        
    if post_update.content is not None:
        post.content = post_update.content
    if post_update.category is not None:
        post.category = post_update.category
    if post_update.images is not None:
        post.images = post_update.images
        
    await post.save()
    
    pd = PostRead.model_validate(post)
    pd.author_name = current_user.username or current_user.email
    pd.author_avatar = current_user.avatar_url
    return pd

@router.delete("/posts/{post_id}")
async def delete_post(post_id: int, current_user = Depends(get_current_user)):
    """删除帖子"""
    post = await Post.get_or_none(id=post_id, is_deleted=False)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    if post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Permission denied")
        
    post.is_deleted = True
    await post.save(update_fields=["is_deleted"])
    
    return {"message": "Post deleted successfully"}
