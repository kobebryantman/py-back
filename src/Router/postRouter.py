from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import List, Optional, Dict
import re
from urllib.parse import unquote
from tortoise.expressions import Q
from src.Mysql.postSql import Post, UserFollowedTopic
from src.Mysql.userSql import User
from src.Pojo.Post import PostCreate, PostRead, PostUpdate, TopicRead, TopicStats, RelatedPostRead
from src.Utils.jwt import get_current_user

router = APIRouter()

def extract_topics(content: str) -> List[str]:
    if not content:
        return []
    matches = re.findall(r"##(.*?)##", content)
    topics = []
    seen = set()
    for m in matches:
        t = m.strip()
        if not t:
            continue
        if t in seen:
            continue
        seen.add(t)
        topics.append(t)
    return topics

def build_post_title(content: str) -> str:
    if not content:
        return ""
    first_line = content.split("\n")[0]
    cleaned = re.sub(r"##(.*?)##", "", first_line).strip()
    if not cleaned:
        cleaned = content.replace("\n", " ").strip()
    return cleaned[:40] + ("..." if len(cleaned) > 40 else "")

def build_post_read(post: Post, user_map: Dict[int, User]) -> PostRead:
    pd = PostRead.model_validate(post)
    user = user_map.get(post.user_id)
    if user:
        pd.author_name = user.username or user.email
        pd.author_avatar = user.avatar_url
    pd.topics = extract_topics(post.content)
    return pd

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
    response.topics = extract_topics(new_post.content)
    return response

@router.get("/posts/", response_model=List[PostRead])
async def list_posts(
    skip: int = 0, 
    limit: int = 10, 
    category: Optional[str] = None,
    sort_by: Optional[str] = "newest",
    topic: Optional[str] = None,
    author_id: Optional[int] = None
):
    """获取帖子列表"""
    query = Post.filter(is_deleted=False)
    if category and category != "all":
        query = query.filter(category=category)
    if topic and topic != "all":
        topic_title = unquote(topic)
        query = query.filter(content__contains=f"##{topic_title}##")
    if author_id:
        query = query.filter(user_id=author_id)
    
    if sort_by == "popular":
        query = query.order_by("-is_pinned", "-views_count", "-likes_count", "-created_at")
    else:
        query = query.order_by("-is_pinned", "-created_at")
    
    posts = await query.offset(skip).limit(limit)
    
    user_ids = list(set([p.user_id for p in posts]))
    users = await User.filter(id__in=user_ids).all()
    user_map = {u.id: u for u in users}
    
    results = [build_post_read(p, user_map) for p in posts]
        
    return results

@router.get("/posts/{post_id}", response_model=PostRead)
async def get_post(post_id: int):
    """获取帖子详情"""
    post = await Post.get_or_none(id=post_id, is_deleted=False)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
        
    post.views_count += 1
    await post.save(update_fields=["views_count"])
    
    pd = PostRead.model_validate(post)
    user = await User.get_or_none(id=post.user_id)
    if user:
        pd.author_name = user.username or user.email
        pd.author_avatar = user.avatar_url
    pd.topics = extract_topics(post.content)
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
    pd.topics = extract_topics(post.content)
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

@router.get("/posts/{post_id}/related-topics", response_model=List[TopicRead])
async def get_post_related_topics(post_id: int, limit: int = 6):
    post = await Post.get_or_none(id=post_id, is_deleted=False)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    base_topics = extract_topics(post.content)
    if not base_topics:
        return []
    query = Q()
    for t in base_topics:
        query |= Q(content__contains=f"##{t}##")
    posts = await Post.filter(is_deleted=False).filter(query).exclude(id=post_id).all()
    topic_map = {}
    base_set = set(base_topics)
    for p in posts:
        topics = extract_topics(p.content)
        for t in topics:
            if t in base_set:
                continue
            stat = topic_map.get(t)
            if not stat:
                stat = {"count": 0, "heat": 0}
                topic_map[t] = stat
            stat["count"] += 1
            stat["heat"] += p.views_count + p.likes_count * 2
    items = []
    for title, stat in topic_map.items():
        heat_score = stat["heat"] + stat["count"] * 20
        heat = max(1, heat_score // 1000)
        items.append(TopicRead(title=title, heat=heat, posts_count=stat["count"]))
    items.sort(key=lambda x: (x.posts_count, x.heat), reverse=True)
    return items[:limit]

@router.get("/topics/hot", response_model=List[TopicRead])
async def get_hot_topics(skip: int = 0, limit: int = 10):
    posts = await Post.filter(is_deleted=False).order_by("-views_count", "-likes_count", "-created_at").limit(200)
    topic_map = {}
    for p in posts:
        topics = extract_topics(p.content)
        if not topics:
            continue
        for t in topics:
            stat = topic_map.get(t)
            if not stat:
                stat = {"count": 0, "heat": 0}
                topic_map[t] = stat
            stat["count"] += 1
            stat["heat"] += p.views_count + p.likes_count * 2
    items = []
    for title, stat in topic_map.items():
        heat_score = stat["heat"] + stat["count"] * 50
        heat = max(1, heat_score // 1000)
        items.append(TopicRead(title=title, heat=heat, posts_count=stat["count"]))
    items.sort(key=lambda x: (x.heat, x.posts_count), reverse=True)
    top_items = items[:30]
    return top_items[skip: skip + limit]

@router.post("/topics/{title}/follow")
async def follow_topic(title: str, current_user = Depends(get_current_user)):
    topic_title = unquote(title)
    await UserFollowedTopic.get_or_create(user_id=current_user.id, topic_title=topic_title)
    return {"message": "Followed successfully"}

@router.delete("/topics/{title}/follow")
async def unfollow_topic(title: str, current_user = Depends(get_current_user)):
    topic_title = unquote(title)
    await UserFollowedTopic.filter(user_id=current_user.id, topic_title=topic_title).delete()
    return {"message": "Unfollowed successfully"}

@router.get("/topics/followed", response_model=List[TopicRead])
async def get_followed_topics(current_user = Depends(get_current_user)):
    followed = await UserFollowedTopic.filter(user_id=current_user.id).all()
    if not followed:
        return []
    
    titles = [f.topic_title for f in followed]
    items = []
    
    # 获取相关帖子的数量（粗略估计）
    for title in titles:
        count = await Post.filter(is_deleted=False, content__contains=f"##{title}##").count()
        # 简单估算热度
        heat = max(1, count * 10)
        items.append(TopicRead(title=title, heat=heat, posts_count=count))
        
    return items

@router.get("/topics/{title}/stats", response_model=TopicStats)
async def get_topic_stats(title: str):
    topic_title = unquote(title)
    posts = await Post.filter(is_deleted=False, content__contains=f"##{topic_title}##").all()
    views = sum(p.views_count for p in posts)
    return TopicStats(posts=len(posts), views=views)

@router.get("/topics/{title}/posts", response_model=List[PostRead])
async def get_topic_posts(
    title: str,
    skip: int = 0,
    limit: int = 10,
    sort_by: Optional[str] = "newest"
):
    topic_title = unquote(title)
    query = Post.filter(is_deleted=False, content__contains=f"##{topic_title}##")
    if sort_by == "popular":
        query = query.order_by("-is_pinned", "-views_count", "-likes_count", "-created_at")
    else:
        query = query.order_by("-is_pinned", "-created_at")
    posts = await query.offset(skip).limit(limit)
    user_ids = list(set([p.user_id for p in posts]))
    users = await User.filter(id__in=user_ids).all()
    user_map = {u.id: u for u in users}
    return [build_post_read(p, user_map) for p in posts]

@router.get("/topics/{title}/related-topics", response_model=List[TopicRead])
async def get_related_topics(title: str, limit: int = 6):
    topic_title = unquote(title)
    posts = await Post.filter(is_deleted=False, content__contains=f"##{topic_title}##").all()
    topic_map = {}
    for p in posts:
        topics = extract_topics(p.content)
        for t in topics:
            if t == topic_title:
                continue
            stat = topic_map.get(t)
            if not stat:
                stat = {"count": 0, "heat": 0}
                topic_map[t] = stat
            stat["count"] += 1
            stat["heat"] += p.views_count + p.likes_count * 2
    items = []
    for title, stat in topic_map.items():
        heat_score = stat["heat"] + stat["count"] * 20
        heat = max(1, heat_score // 1000)
        items.append(TopicRead(title=title, heat=heat, posts_count=stat["count"]))
    items.sort(key=lambda x: (x.posts_count, x.heat), reverse=True)
    return items[:limit]

@router.get("/topics/{title}/related-posts", response_model=List[RelatedPostRead])
async def get_related_posts(title: str, limit: int = 5):
    topic_title = unquote(title)
    posts = await Post.filter(is_deleted=False, content__contains=f"##{topic_title}##").order_by(
        "-views_count", "-likes_count", "-created_at"
    ).limit(limit)
    return [RelatedPostRead(id=p.id, title=build_post_title(p.content)) for p in posts]
