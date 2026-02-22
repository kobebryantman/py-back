from fastapi import APIRouter, Depends
from typing import Dict, Any
from src.Router.userRouter import get_current_user
from src.Pojo import User
from src.Services.StatisticsService import StatisticsService

router = APIRouter(prefix="/stats", tags=["Statistics"])

@router.get("/activity", summary="获取用户活跃度统计")
async def get_activity_stats(user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return await StatisticsService.get_user_activity_stats(user.id)

@router.get("/questions", summary="获取题目练习统计")
async def get_question_stats(user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return await StatisticsService.get_question_stats(user.id)

@router.get("/interviews", summary="获取面试统计")
async def get_interview_stats(user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return await StatisticsService.get_interview_stats(user.id)
