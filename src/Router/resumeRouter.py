from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, status, Query
from fastapi import Body
from tortoise.transactions import in_transaction
from ..Mysql.resumeSql import Resume
from ..Mysql.resumeTemplateSql import ResumeTemplate
from ..Pojo.Resume import (
    ResumeCreate, ResumeUpdate, ResumeRead,
    ResumeTemplateCreate, ResumeTemplateUpdate, ResumeTemplateRead
)
from .userRouter import get_current_user, require_role
from ..Mysql.userSql import User

router = APIRouter()

# -----------------------
# 依赖注入函数
# -----------------------

async def get_resume_by_id(resume_id: int, current_user: User = Depends(get_current_user)):
    """
    获取当前用户的指定简历
    """
    resume = await Resume.filter(id=resume_id, user_id=current_user.id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="简历不存在")
    return resume

async def get_template_by_id(template_id: int, include_inactive: bool = False):
    """
    获取指定模板
    """
    query = ResumeTemplate.filter(id=template_id)
    if not include_inactive:
        query = query.filter(is_active=True)
    template = await query.first()
    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模板不存在")
    return template

async def get_template_by_id_include_inactive(template_id: int):
    """
    获取指定模板（包括非活跃模板）
    """
    return await get_template_by_id(template_id, include_inactive=True)

# -----------------------
# 简历相关接口
# -----------------------

@router.post("/resumes/", response_model=ResumeRead, status_code=status.HTTP_201_CREATED)
async def create_resume(
    resume_data: ResumeCreate,
    current_user: User = Depends(get_current_user)
):
    """
    创建新简历
    """
    async with in_transaction():
        # 如果设置为默认简历，先将该用户的其他简历设置为非默认
        if resume_data.is_default:
            await Resume.filter(user_id=current_user.id, is_default=True).update(is_default=False)
        
        new_resume = await Resume.create(
            user_id=current_user.id,
            template_id=resume_data.template_id,
            resume_name=resume_data.resume_name,
            resume_data=resume_data.resume_data,
            is_default=resume_data.is_default
        )
    
    return ResumeRead.model_validate(new_resume)

@router.get("/resumes/", response_model=List[ResumeRead])
async def get_user_resumes(
    page: int = Query(default=1, ge=1, description="页码"),
    limit: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user)
):
    """
    获取当前用户的所有简历（分页）
    """
    offset = (page - 1) * limit
    resumes = await Resume.filter(user_id=current_user.id).order_by("-is_default", "-updated_at").offset(offset).limit(limit).all()
    return [ResumeRead.model_validate(resume) for resume in resumes]

@router.get("/resumes/{resume_id}", response_model=ResumeRead)
async def get_resume(
    resume: Resume = Depends(get_resume_by_id)
):
    """
    获取指定简历
    """
    return ResumeRead.model_validate(resume)

@router.put("/resumes/{resume_id}", response_model=ResumeRead)
async def update_resume(
    resume: Resume = Depends(get_resume_by_id),
    resume_data: ResumeUpdate = Body(...)
):
    """
    更新简历信息
    """
    async with in_transaction():
        # 如果设置为默认简历，先将该用户的其他简历设置为非默认
        if resume_data.is_default:
            await Resume.filter(user_id=resume.user_id, is_default=True).update(is_default=False)
        
        # 更新字段
        update_data = resume_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(resume, field, value)
        
        await resume.save()
    
    return ResumeRead.model_validate(resume)

@router.delete("/resumes/{resume_id}")
async def delete_resume(
    resume: Resume = Depends(get_resume_by_id)
):
    """
    删除简历
    """
    await resume.delete()
    return {"message": "简历删除成功"}

# -----------------------
# 简历模板相关接口
# -----------------------

@router.post("/resume-templates/", response_model=ResumeTemplateRead, status_code=status.HTTP_201_CREATED)
async def create_resume_template(
    template_data: ResumeTemplateCreate,
    current_user: User = Depends(require_role("admin"))
):
    """
    创建简历模板（仅管理员）
    """
    new_template = await ResumeTemplate.create(
        template_name=template_data.template_name,
        img_url=template_data.img_url,
        template_url=template_data.template_url
    )
    
    return ResumeTemplateRead.model_validate(new_template)

@router.get("/resume-templates/", response_model=List[ResumeTemplateRead])
async def get_resume_templates(
    page: int = Query(default=1, ge=1, description="页码"),
    limit: int = Query(default=10, ge=1, le=100, description="每页数量")
):
    """
    获取所有简历模板（分页）
    """
    offset = (page - 1) * limit
    templates = await ResumeTemplate.filter(is_active=True).order_by("id").offset(offset).limit(limit).all()
    # 返回时将 img_url 和 template_url 置空，前端使用本地模板
    result = []
    for template in templates:
        resp = ResumeTemplateRead.model_validate(template)
        resp.img_url = ""
        resp.template_url = None
        result.append(resp)
    return result

@router.get("/resume-templates/{template_id}", response_model=ResumeTemplateRead)
async def get_resume_template(
    template: ResumeTemplate = Depends(get_template_by_id)
):
    """
    获取指定简历模板
    """
    resp = ResumeTemplateRead.model_validate(template)
    resp.img_url = ""
    resp.template_url = None
    return resp

@router.put("/resume-templates/{template_id}", response_model=ResumeTemplateRead)
async def update_resume_template(
    template: ResumeTemplate = Depends(get_template_by_id_include_inactive),
    template_data: ResumeTemplateUpdate = Body(...),
    current_user: User = Depends(require_role("admin"))
):
    """
    更新简历模板（仅管理员）
    """
    # 更新字段
    update_data = template_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(template, field, value)
    
    await template.save()
    return ResumeTemplateRead.model_validate(template)

@router.delete("/resume-templates/{template_id}")
async def delete_resume_template(
    template: ResumeTemplate = Depends(get_template_by_id_include_inactive),
    current_user: User = Depends(require_role("admin"))
):
    """
    软删除简历模板（仅管理员）
    """
    template.is_active = False
    await template.save()
    return {"message": "模板删除成功"}
