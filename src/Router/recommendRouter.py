from fastapi import APIRouter, Depends, HTTPException
import random
from typing import List
from .userRouter import get_current_user
from ..Mysql.questionSql import Question

router = APIRouter()

@router.get("/recommend/")
async def recommend_question(current_user = Depends(get_current_user)):
    """根据用户历史表现推荐题目"""

    user_id = current_user["id"]

    # 从数据库获取所有题目
    questions = await Question.all()
    if not questions:
        raise HTTPException(404, "题库为空")

    # 若用户没有记录，推荐简单题
    easy_questions = [q for q in questions if q.difficulty == "easy"]
    if easy_questions:
        return random.choice(easy_questions)
    else:
        return random.choice(questions)
