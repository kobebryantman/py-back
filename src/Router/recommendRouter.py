from fastapi import APIRouter, Depends, HTTPException
import random
from typing import List
from userRouter import get_current_user
from questionsRouter import question_bank
from recordRouter import records

router = APIRouter()

@router.get("/recommend/")
def recommend_question(current_user = Depends(get_current_user)):
    """根据用户历史表现推荐题目"""

    user_id = current_user["id"]
    user_records = [r for r in records if r["user_id"] == user_id]

    if not question_bank:
        raise HTTPException(404, "题库为空")

    # 若用户没有记录，推荐简单题
    if not user_records:
        easy_questions = [q for q in question_bank if q["difficulty"] == "easy"]
        return random.choice(easy_questions) if easy_questions else random.choice(question_bank)

    # 统计用户错题多的 category
    wrong = [r for r in user_records if not r["correct"]]

    if wrong:
        from collections import Counter
        wrong_count = Counter()

        for r in wrong:
            q = next((x for x in question_bank if x["id"] == r["question_id"]), None)
            if q:
                wrong_count[q["category"]] += 1

        # 找到用户最弱的分类
        weak_category = wrong_count.most_common(1)[0][0]

        candidates = [q for q in question_bank if q["category"] == weak_category]
        if candidates:
            return random.choice(candidates)

    # 没有明显弱项 → 随机推荐
    return random.choice(question_bank)
