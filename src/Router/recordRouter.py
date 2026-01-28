from fastapi import APIRouter, HTTPException, Depends
from typing import List

from ..Mysql import User
from ..Pojo.Record import RecordCreate, RecordRead
from ..Mysql.UserAnswerRecord import UserAnswerRecord
from ..Mysql.questionSql import Question
from .userRouter import get_current_user
from tortoise.contrib.pydantic import pydantic_model_creator

router = APIRouter()

UserAnswerRecordRead = pydantic_model_creator(UserAnswerRecord, name="UserAnswerRecordRead")

@router.post("/record/", response_model=UserAnswerRecordRead)
async def create_record(
    data: RecordCreate,
    current_user: User=Depends(get_current_user)
):
    """ 记录用户每次做题记录  """
    question = await Question.get_or_none(id=data.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")
    record = await UserAnswerRecord.create(
        user_id=current_user.id,
        question_id=data.question_id,
        score=100 ,
        answer_text=data.user_answer,
        is_correct= True,
        duration_ms=data.time_used * 1000 if data.time_used else None
    )
    return record


@router.get("/record/my", response_model=List[UserAnswerRecordRead])
async def get_my_records(current_user=Depends(get_current_user)):
    """获取当前用户全部做题记录"""
    records = await UserAnswerRecord.filter(user_id=current_user.id).order_by("-created_at")
    return records


@router.get("/record/stat")
async def get_my_statistics(current_user=Depends(get_current_user)):
    """统计数据：正确率、练习次数、最常见错误分类等"""
    records = await UserAnswerRecord.filter(user_id=current_user.id)
    if not records:
        return {
            "total": 0,
            "correct": 0,
            "accuracy": 0.0
        }
    total = len(records)
    correct = len([r for r in records if r.is_correct])
    accuracy = correct / total if total > 0 else 0.0
    return {
        "total": total,
        "correct": correct,
        "accuracy": round(accuracy, 2)
    }


@router.get("/record/{record_id}", response_model=UserAnswerRecordRead)
async def get_record_detail(
    record_id: int,
    current_user=Depends(get_current_user)
):
    """获取单条做题记录详情"""
    record = await UserAnswerRecord.get_or_none(
        id=record_id,
        user_id=current_user.id
    )
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return record


@router.get("/record/latest", response_model=UserAnswerRecordRead)
async def get_latest_record(current_user=Depends(get_current_user)):
    """获取最新的做题记录"""
    record = await UserAnswerRecord.filter(
        user_id=current_user.id
    ).order_by("-created_at").first()
    
    if not record:
        raise HTTPException(status_code=404, detail="暂无记录")
    return record
