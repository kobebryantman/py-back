from fastapi import APIRouter, HTTPException, Depends
from typing import List
from ..Pojo.Record import RecordCreate, RecordRead
from userRouter import get_current_user

router = APIRouter()

# 模拟数据库
records = []

@router.post("/record/", response_model=RecordRead)
def create_record(
    data: RecordCreate,
    current_user=Depends(get_current_user)
):
    """记录用户每次做题记录"""
    new_record = {
        "id": len(records) + 1,
        "user_id": current_user["id"],
        **data.dict()
    }
    records.append(new_record)
    return new_record


@router.get("/record/my", response_model=List[RecordRead])
def get_my_records(current_user=Depends(get_current_user)):
    """获取当前用户全部做题记录"""
    return [r for r in records if r["user_id"] == current_user["id"]]


@router.get("/record/stat")
def get_my_statistics(current_user=Depends(get_current_user)):
    """统计数据：正确率、练习次数、最常见错误分类等"""
    my = [r for r in records if r["user_id"] == current_user["id"]]

    if not my:
        return {"message": "no records"}

    total = len(my)
    correct = len([r for r in my if r["correct"]])
    accuracy = correct / total

    return {
        "total": total,
        "correct": correct,
        "accuracy": round(accuracy, 2)
    }
