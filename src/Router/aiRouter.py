from fastapi import APIRouter, Depends, HTTPException
from questionsRouter import question_bank
from userRouter import get_current_user
import requests

router = APIRouter()

AI_API_URL = "https://api.openai.com/v1/chat/completions"
AI_API_KEY = "你的key"

def call_ai(prompt: str) -> str:
    """调用 AI（OpenAI/DeepSeek）生成内容"""
    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}]
    }

    resp = requests.post(AI_API_URL, json=payload, headers=headers)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


@router.get("/ai/analysis/{question_id}")
def ai_analysis(question_id: int, current_user=Depends(get_current_user)):
    """AI 自动解析题目 + 解题思路"""
    q = next((x for x in question_bank if x["id"] == question_id), None)
    if not q:
        raise HTTPException(404, "Question not found")

    prompt = f"""
请为下面的面试题生成详细解析：
标题：{q['title']}
描述：{q['description']}

请提供：
1. 解题思路（详细）
2. 常见错误分析
3. 时间复杂度 & 空间复杂度
4. 示例代码（Python）
"""

    analysis = call_ai(prompt)
    return {"question_id": question_id, "analysis": analysis}



@router.post("/ai/check_code/{question_id}")
def ai_check_code(question_id: int, code: str, current_user=Depends(get_current_user)):
    """AI 自动评价用户代码"""
    q = next((x for x in question_bank if x["id"] == question_id), None)
    if not q:
        raise HTTPException(404, "Question not found")

    prompt = f"""
请帮我评估一段代码是否正确解决题目，并给出评分：
题目：{q['title']}
描述：{q['description']}

用户代码：
{code}

请给出：
- 正确性分析
- 风格建议
- 优化建议
- 打分（0-100）
"""

    result = call_ai(prompt)
    return {"evaluation": result}
