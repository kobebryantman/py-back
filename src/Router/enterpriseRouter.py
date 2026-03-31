from fastapi import APIRouter, HTTPException, Depends
from typing import List
from src.Mysql.enterpriseSql import Enterprise
from src.Pojo.Enterprise import EnterpriseCreate, EnterpriseUpdate, EnterpriseRead
from src.Mysql.userSql import User
from src.Router.userRouter import get_current_user

router = APIRouter()


@router.post("/enterprise", response_model=EnterpriseRead)
async def create_enterprise(
    enterprise: EnterpriseCreate,
    current_user: User = Depends(get_current_user)
):
    """创建企业信息（需登录）"""
    # 检查是否已有企业信息
    existing = await Enterprise.filter(user_id=current_user.id).first()
    if existing:
        raise HTTPException(status_code=400, detail="企业信息已存在")

    db_enterprise = await Enterprise.create(
        user_id=current_user.id,
        company_name=enterprise.company_name,
        company_size=enterprise.company_size,
        industry=enterprise.industry,
        contact_email=enterprise.contact_email,
        contact_phone=enterprise.contact_phone,
        description=enterprise.description,
        logo_url=enterprise.logo_url,
        website=enterprise.website,
    )
    return db_enterprise


@router.get("/enterprise/me", response_model=EnterpriseRead)
async def get_my_enterprise(current_user: User = Depends(get_current_user)):
    """获取当前用户的企业信息"""
    enterprise = await Enterprise.filter(user_id=current_user.id).first()
    if not enterprise:
        raise HTTPException(status_code=404, detail="企业信息不存在")
    return enterprise


@router.put("/enterprise/me", response_model=EnterpriseRead)
async def update_my_enterprise(
    enterprise: EnterpriseUpdate,
    current_user: User = Depends(get_current_user)
):
    """更新当前用户的企业信息"""
    db_enterprise = await Enterprise.filter(user_id=current_user.id).first()
    if not db_enterprise:
        raise HTTPException(status_code=404, detail="企业信息不存在")

    update_data = enterprise.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_enterprise, key, value)
    await db_enterprise.save()

    return db_enterprise


@router.delete("/enterprise/me")
async def delete_my_enterprise(current_user: User = Depends(get_current_user)):
    """删除当前用户的企业信息"""
    db_enterprise = await Enterprise.filter(user_id=current_user.id).first()
    if not db_enterprise:
        raise HTTPException(status_code=404, detail="企业信息不存在")

    await db_enterprise.delete()
    return {"message": "删除成功"}


@router.get("/enterprises", response_model=List[EnterpriseRead])
async def list_verified_enterprises(skip: int = 0, limit: int = 20):
    """获取已认证的企业列表"""
    enterprises = await Enterprise.filter(verified=True).offset(skip).limit(limit)
    return enterprises
