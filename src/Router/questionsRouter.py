import hashlib
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
import random
from tortoise.contrib.pydantic import pydantic_model_creator
from fastapi import status
from ..Mysql.UserAnswerRecord import UserAnswerRecord
from ..Mysql.UserFavoriteQuestion import UserFavoriteQuestion
from ..Mysql.questionSql import Question
from ..Pojo import User
from ..Pojo.Questions import BatchCreateResp, FavoriteOut
from ..Pojo.UserAnswer import AnswerSubmitReq
from ..Router.userRouter import get_current_user, require_role

router = APIRouter()

QuestionRead = pydantic_model_creator(Question, name="QuestionRead")
QuestionCreate = pydantic_model_creator(Question, name="QuestionCreate", exclude_readonly=True)
QuestionUpdate = pydantic_model_creator(Question, name="QuestionUpdate", exclude_readonly=True)
QuestionBaseSimply = pydantic_model_creator(Question, name="QuestionBaseSimply", exclude=("description"))


# ================================
#        Admin: CRUD
# ================================

@router.post("/questions/", status_code=status.HTTP_201_CREATED, response_model=BatchCreateResp)
async def create_question(
        questions: List[QuestionCreate],
        current_user=Depends(require_role("admin"))
):
    print(questions)
    if not questions:
        raise HTTPException(status_code=400, detail="题目列表为空")
    """管理员新增题目"""
    result = await Question.bulk_create(
        [Question(**q.model_dump()) for q in questions],
        ignore_conflicts=True
    )
    if result is None:
        inserted_count = 0
    else:
        inserted_count = len(result)
    return BatchCreateResp(inserted=inserted_count, total=len(questions))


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


async def _get_question(question_id: int) -> Question:
    q = await Question.get_or_none(id=question_id)
    if not q:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Question not found")
    return q


# 收藏/取消收藏（Toggle）
@router.post("/favorited/{question_id}", summary="收藏/取消收藏题目")
async def toggle_favorite(
        question: Question = Depends(_get_question),
        user: User = Depends(get_current_user)
):
    """
    如果已经收藏就删除，否则新增；返回操作后的收藏状态。
    """
    fav, created = await UserFavoriteQuestion.get_or_create(
        user_id=user.id,
        question_id=question.id,
        defaults={"created_at": datetime.now(timezone.utc)}
    )
    if not created:
        await fav.delete()
        return {"favorited": False}
    return {"favorited": True}


#  获取用户全部收藏
@router.get("/favorited/", response_model=List[FavoriteOut])
async def list_favorites(user: User = Depends(get_current_user)):
    favorites = await UserFavoriteQuestion.filter(user_id=user.id).order_by("-created_at")
    
    result = []
    for fav in favorites:
        question = await Question.get_or_none(id=fav.question_id)
        if question:
            result.append({
                "id": fav.id,
                "question": {
                    "id": question.id,
                    "title": question.title,
                    "description": question.description,
                    "difficulty": question.difficulty,
                    "category": question.category,
                    "tags": question.tags
                },
                "created_at": fav.created_at
            })
    
    return result

@router.get("/favorited/{question_id}", response_model=bool)
async def is_favorites(question_id: int, user: User = Depends(get_current_user)):
    obj = await UserFavoriteQuestion.get_or_none(user_id=user.id, question_id=question_id)
    return obj != None

# 获取单个题目详情
@router.get("/question/{question_id}", response_model=QuestionRead)
async def get_question_detail(
        question_id: int,
):
    obj = await Question.get_or_none(id=question_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Question not found")
    return await QuestionRead.from_tortoise_orm(obj)

@router.get("/questions/random", response_model=QuestionRead)
async def get_random_question(
        difficulty: Optional[str] = None,
        category: Optional[str] = None,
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

# ================================
#        Daily Challenge
# ================================

@router.get("/questions/daily", response_model=QuestionRead)
async def daily_question(current_user=Depends(get_current_user)):
    """每日一题：按用户 ID + 日期哈希，24h 内同一用户返回同一题"""
    user_id = current_user.id
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_str = today.strftime("%Y-%m-%d")
    seed = int(hashlib.md5(f"{user_id}{today_str}".encode()).hexdigest(), 16)
    total = await Question.all().count()
    if total == 0:
        raise HTTPException(status_code=404, detail="No question available")
    offset = seed % total
    obj = await Question.all().offset(offset).first()
    return await QuestionRead.from_tortoise_orm(obj)


@router.post("/question/submit", summary="提交答案（含成绩/答案/耗时）")
async def answer_submit_v2(
    req: AnswerSubmitReq,
    current_user: User = Depends(get_current_user)
):
    record = await submit_answer_v2(
        user_id=current_user.id,
        question_id=req.question_id,
        answer_text=req.answer_text,
        duration_ms=req.duration_ms
    )
    return {
        "record_id": record.id,
        "is_correct": record.is_correct,
        "score": record.score
    }

@router.get("/answer/stats", summary="我的答题统计（含平均分/总次数）")
async def my_stats_v2(current_user=Depends(get_current_user)):
    stats = await user_stats_v2(current_user.id)
    return stats


async def submit_answer_v2(
    user_id: int,
    question_id: int,
    answer_text: str,
    duration_ms: Optional[int]
) -> UserAnswerRecord:
    """返回创建/更新的答题记录"""
    # 1. 取题目标准答案
    question = await Question.get_or_none(id=question_id)

    # 2. 判分
    # is_correct = question.standard_answer.strip() == answer_text.strip()
    is_correct = True
    score = 100 if is_correct else 0   # 这里可按题型给分

    # 3. 存库
    record, _ = await UserAnswerRecord.update_or_create(
        user_id=user_id,
        question_id=question_id,
        defaults={
            "answer_text": answer_text,
            "is_correct": is_correct,
            "score": score,
            "duration_ms": duration_ms or 0,
            "answered_at": datetime.now(timezone.utc),
        }
    )
    return record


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


# ================================
#        Question Count
# ================================

@router.get("/questions/count", summary="获取题目总数")
async def get_questions_count(
) -> dict:
    """查询题目总数量"""
    count = await Question.all().count()
    return {"total": count}

@router.get("/favorited/count/", summary="获取用户收藏题目总数")
async def get_favorite_count(
    user: User = Depends(get_current_user)
) -> dict:
    """查询用户收藏的题目总数量"""
    user_id = user.id
    count = await UserFavoriteQuestion.filter(user_id=user_id).count()
    return {"total": count}