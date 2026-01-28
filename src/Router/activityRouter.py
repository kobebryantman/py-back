from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from src.Router.userRouter import get_current_user
from src.Services.ActivityService import ActivityService
from src.Pojo.Activity import ActivityCreate, ActivityRead, ActivityStats
from src.Mysql.userSql import User

router = APIRouter()


@router.post("/activities/", response_model=ActivityRead, status_code=status.HTTP_201_CREATED)
async def create_activity(
    activity_data: ActivityCreate,
    current_user: User = Depends(get_current_user)
):
    activity = await ActivityService.create_activity(
        user_id=current_user.id,
        activity_type=activity_data.activity_type,
        metadata=activity_data.metadata
    )
    return ActivityRead.model_validate(activity)


@router.get("/activities/me", response_model=List[ActivityRead])
async def get_my_activities(
    limit: int = 100,
    current_user: User = Depends(get_current_user)
):
    activities = await ActivityService.get_user_activities(current_user.id, limit)
    return [ActivityRead.model_validate(activity) for activity in activities]


@router.get("/activities/me/stats", response_model=ActivityStats)
async def get_my_activity_stats(
    current_user: User = Depends(get_current_user)
):
    stats = await ActivityService.get_user_activity_stats(current_user.id)
    return stats


@router.get("/activities/user/{user_id}", response_model=List[ActivityRead])
async def get_user_activities(
    user_id: int,
    limit: int = 100,
    current_user: User = Depends(get_current_user)
):
    # 只有管理员或用户自己可以查看用户的活动
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    activities = await ActivityService.get_user_activities(user_id, limit)
    return [ActivityRead.model_validate(activity) for activity in activities]
