from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
import random
from tortoise.contrib.pydantic import pydantic_model_creator
from fastapi import status
from ..Mysql import UserAnswerRecord
from ..Mysql.questionSql import Question
from ..Pojo.Questions import BatchCreateResp
from ..Pojo.UserAnswer import AnswerSubmitReq
from ..Router.userRouter import get_current_user, require_role

router = APIRouter()

QuestionRead      = pydantic_model_creator(Question, name="QuestionRead")
QuestionCreate    = pydantic_model_creator(Question, name="QuestionCreate",   exclude_readonly=True)
QuestionUpdate    = pydantic_model_creator(Question, name="QuestionUpdate",   exclude_readonly=True)
QuestionBaseSimply= pydantic_model_creator(Question, name="QuestionBaseSimply", exclude=("id","description"))

# ================================
#        Admin: CRUD
# ================================

@router.post("/questions/",status_code=status.HTTP_201_CREATED, response_model=BatchCreateResp)
async def create_question(
    questions: List[QuestionCreate],
    current_user=Depends(require_role("admin"))
):
    if not questions:
        raise HTTPException(status_code=400, detail="题目列表为空")
    """管理员新增题目"""
    inserted = await Question.bulk_create(
        [Question(**q.model_dump()) for q in questions],
        ignore_conflicts=True
    )
    return BatchCreateResp(inserted=len(inserted), total=len(questions))


@router.put("/questions/{question_id}", response_model=QuestionRead)
async def update_question(
    question_id: int,
    q: QuestionUpdate,
    current_user=Depends(require_role("admin"))
):
    if not current_user:
        raise HTTPException(status_code=403, detail="Permission denied")
    """管理员更新题目"""
    obj = await Question.get_or_none(id=question_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Question not found")
    await obj.update_from_dict(q.model_dump(exclude_unset=True))
    await obj.save()
    return await QuestionRead.from_tortoise_orm(obj)


@router.delete("/questions/{question_id}")
async def delete_question(
    question_id: int,
    current_user=Depends(require_role("admin"))
):
    """管理员删除题目"""
    if not current_user:
        raise HTTPException(status_code=403, detail="Permission denied")
    deleted_count = await Question.filter(id=question_id).delete()
    if deleted_count == 0:
        raise HTTPException(status_code=404, detail="Question not found")
    return {"message": "Question deleted"}


# ================================
#        User: Query
# ================================

@router.get("/questions/", response_model=List[QuestionBaseSimply])
async def list_questions(
    start: int = Query(..., ge=1, le=20, description="起始题号(1-20)"),
    end: int = Query(..., ge=1, le=20, description="结束题号(1-20)"),
) -> List[QuestionBaseSimply]:
    """返回题号区间 [start, end] 的精简题目（不含 id、description）"""
    if start > end:
        raise HTTPException(status_code=400, detail="start 不能大于 end")

    total = await Question.all().count()  # 先异步取整
    if end > total:
        # 区间超界，把 end 截断到最后一题
        end = total
    count = end - start + 1
    if start + count - 1 > total:
        raise HTTPException(status_code=400, detail="区间超出题库总数")

    rows = await Question.all().order_by("id").offset(start - 1).limit(count)
    return [await QuestionBaseSimply.from_tortoise_orm(q) for q in rows]


@router.get("/questions/random", response_model=QuestionRead)
async def get_random_question(
    difficulty: Optional[str] = None,
    category: Optional[str] = None,
    current_user=Depends(get_current_user)
):
    """随机获得一道题，可筛选难度和类型"""
    filters = {}
    if difficulty:
        filters["difficulty"] = difficulty
    if category:
        filters["category"] = category

    qs = await Question.filter(**filters).all()
    if not qs:
        raise HTTPException(status_code=404, detail="No question available")
    obj = random.choice(qs)
    return await QuestionRead.from_tortoise_orm(obj)


@router.get("/questions/{question_id}", response_model=QuestionRead)
async def get_question_detail(
    question_id: int,
    current_user=Depends(get_current_user)
):
    """获取题目详情"""
    obj = await Question.get_or_none(id=question_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Question not found")
    return await QuestionRead.from_tortoise_orm(obj)


# ================================
#        Daily Challenge
# ================================

from datetime import datetime, timedelta
import hashlib

@router.get("/questions/daily", response_model=QuestionRead)
async def daily_question(current_user=Depends(get_current_user)):
    """每日一题：按用户 ID + 日期哈希，24h 内同一用户返回同一题"""
    user_id = current_user["id"]
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    seed = int(hashlib.md5(f"{user_id}{today_str}".encode()).hexdigest(), 16)
    total = await Question.all().count()
    if total == 0:
        raise HTTPException(status_code=404, detail="No question available")
    offset = seed % total
    obj = await Question.all().offset(offset).first()
    return await QuestionRead.from_tortoise_orm(obj)



@router.post("/submit", summary="提交答案（含成绩/答案/耗时）")
async def answer_submit_v2(
    req: AnswerSubmitReq,
    current_user=Depends(get_current_user)
):
    """必填：score、answer_text、is_correct；耗时可空"""
    record = await submit_answer_v2(
        user_id=current_user.id,
        question_id=req.question_id,
        score=req.score,
        answer_text=req.answer_text,
        is_correct=req.is_correct,
        duration_ms=req.duration_ms
    )
    return {"record_id": record.id, "is_correct": req.is_correct}


@router.get("/me/stats", summary="我的答题统计（含平均分/总次数）")
async def my_stats_v2(current_user=Depends(get_current_user)):
    stats = await user_stats_v2(current_user.id)
    return stats


async def submit_answer_v2(
    user_id: int,
    question_id: int,
    score: int,
    answer_text: str,
    is_correct: bool,
    duration_ms: Optional[int] = None
) -> UserAnswerRecord:
    """写入一条含成绩/答案/耗时的记录"""
    return await UserAnswerRecord.create(
        user_id=user_id,
        question_id=question_id,
        score=score,
        answer_text=answer_text,
        is_correct=is_correct,
        duration_ms=duration_ms
)


async def user_stats_v2(user_id: int) -> dict:
    """个人维度：总次数、平均分、平均耗时"""
    total = await UserAnswerRecord.filter(user_id=user_id).count()
    if total == 0:
        return {"total": 0, "avg_score": 0, "avg_duration_ms": None}

    from tortoise.functions import Avg
    avg_score = (
        await UserAnswerRecord.filter(user_id=user_id)
        .annotate(avg=Avg("score"))
        .values("avg")
    )[0]["avg"] or 0

    avg_duration = (
        await UserAnswerRecord.filter(user_id=user_id, duration_ms__not_isnull=True)
        .annotate(avg=Avg("duration_ms"))
        .values("avg")
    )[0]["avg"]

    return {
        "total": total,
        "avg_score": round(avg_score, 2),
        "avg_duration_ms": round(avg_duration, 0) if avg_duration else None
    }