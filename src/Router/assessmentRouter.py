from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from src.Router.userRouter import get_current_user
from src.Services.AssessmentService import AssessmentService
from src.Pojo.Assessment import AssessmentCreate, AssessmentRead, AssessmentStats
from src.Mysql.userSql import User

router = APIRouter()


@router.post("/assessments/", response_model=AssessmentRead, status_code=status.HTTP_201_CREATED)
async def create_assessment(
    assessment_data: AssessmentCreate,
    current_user: User = Depends(get_current_user)
):
    assessment = await AssessmentService.create_assessment(
        user_id=current_user.id,
        assessment_type=assessment_data.assessment_type,
        assessment_data=assessment_data.assessment_data,
        related_id=assessment_data.related_id,
        status=assessment_data.status
    )
    return AssessmentRead.model_validate(assessment)


@router.get("/assessments/me", response_model=List[AssessmentRead])
async def get_my_assessments(
    assessment_type: str = None,
    current_user: User = Depends(get_current_user)
):
    assessments = await AssessmentService.get_user_assessments(
        current_user.id,
        assessment_type
    )
    return [AssessmentRead.model_validate(assessment) for assessment in assessments]


@router.get("/assessments/me/stats", response_model=AssessmentStats)
async def get_my_assessment_stats(
    current_user: User = Depends(get_current_user)
):
    stats = await AssessmentService.get_user_assessment_stats(current_user.id)
    return stats


@router.get("/assessments/user/{user_id}", response_model=List[AssessmentRead])
async def get_user_assessments(
    user_id: int,
    assessment_type: str = None,
    current_user: User = Depends(get_current_user)
):
    # 只有管理员或用户自己可以查看用户的评估
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied"
        )
    assessments = await AssessmentService.get_user_assessments(
        user_id,
        assessment_type
    )
    return [AssessmentRead.model_validate(assessment) for assessment in assessments]
