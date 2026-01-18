from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime

router = APIRouter()


# 定义表单数据的 Pydantic 模型
class AgricultureInfo(BaseModel):
    cropType: str
    area: str
    plantDate: str
    harvestDate: Optional[str] = None
    temperature: Optional[str] = None
    humidity: Optional[str] = None
    rainfall: Optional[str] = None
    soilType: Optional[str] = None
    fertilizerType: Optional[str] = None
    fertilizerAmount: Optional[str] = None

    # model_config = {"from_attributes": True}  # ← 必须加

@router.post('/agriculture/')
async def create_agriculture_info(data: AgricultureInfo):
    try:
        # 添加时间戳
        record = data.model_dump()
        record["id"] = len(agriculture_data) + 1
        record["created_at"] = datetime.now().isoformat()

        # 存储到数组中
        agriculture_data.append(record)

        return {
            "status": 200,
            "msg": "提交成功",
            "data": {
                "id": record["id"],
                "created_at": record["created_at"]
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")

















# 使用数组加字典模拟数据库存储
agriculture_data: List[Dict] = []