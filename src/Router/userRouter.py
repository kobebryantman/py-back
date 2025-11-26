# /app/routers/user.py
import os
from typing import List
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Body
from fastapi import status
from jose import jwt, JWTError
from ..Mysql.userSql import User
from ..Pojo.User import UserCreate, UserRead, UserLogin, UserUpdate
from tortoise.contrib.pydantic import pydantic_model_creator
from ..Utils.jwt import (
    hash_password,
    verify_password,
    create_access_token,
    SECRET_KEY,
    ALGORITHM,
    oauth2_scheme
)

router = APIRouter()

# 存放头像的目录
AVATAR_DIR = "static/avatars"
os.makedirs(AVATAR_DIR, exist_ok=True)

# -----------------------
# Helpers / Utilities
# -----------------------
async def _get_user_by_email(email: str) -> UserRead:
    return await User.get_or_none(email = email)

async def _get_user_by_id(user_id: int) -> UserRead:
    return await User.get_or_none(id = user_id)

def send_verification_email(email: str, user_id: int) -> str:
    """
    模拟发送验证邮件 — 本地调试时直接打印链接到控制台。
    生产环境请替换为真实 SMTP。
    """
    token = create_access_token({"sub": str(user_id), "scope": "email_verify"})
    verify_url = f"http://localhost:8000/verify?token={token}"

    # 模拟发送（打印）
    print("\n--- 发送验证邮件（模拟） ---")
    print(f"收件人: {email}")
    print(f"验证链接: {verify_url}\n")

    return token

def send_reset_email(email: str, user_id: int) -> str:
    """
    模拟发送重置密码邮件
    """
    token = create_access_token({"sub": str(user_id), "scope": "password_reset"})
    reset_url = f"http://localhost:8000/reset_password?token={token}"

    print("\n--- 发送重置密码邮件（模拟） ---")
    print(f"收件人: {email}")
    print(f"重置链接: {reset_url}\n")

    return token

# -----------------------
# Auth / Current user
# -----------------------
# 获取当前登录用户
async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return user


# 权限控制依赖
def require_role(role: str)->str:
    async def role_checker(current_user=Depends(get_current_user)):
        if current_user.role != role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return current_user
    return role_checker


# -----------------------
# 注册 / 登录 / 列表
# -----------------------

UserReadSimple = pydantic_model_creator(User, name="UserRead", exclude=("hashed_password",))

@router.post("/register/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate):
    """创建用户（默认 role=user，is_verified=False），并发送验证邮件（模拟）"""
    if await _get_user_by_email(user.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    if(user.re_password != user.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The second is different");
        # 创建用户
    new_user = await User.create(
        email=user.email,
        hashed_password=hash_password(user.re_password),
        role="user",
        is_verified=False,
    )

    # 发送邮箱验证（模拟）
    send_verification_email(new_user.email, new_user.id)

    # 返回用户只含公开字段（UserRead）
    return UserRead.model_validate(new_user)

@router.post("/login/")
async def login(user: UserLogin):
    """
    用户登录并生成 JWT（仅允许已验证邮箱登录）
    """
    db_user = await _get_user_by_email(user.email)
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    if not db_user.is_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    token = create_access_token({"sub": str(db_user.id)})
    return {"access_token": token, "token_type": "bearer"}

@router.get("/users/", response_model=List[UserReadSimple])
async def get_users(current_user=Depends(require_role("admin"))):
    """
    管理员接口：返回所有用户（管理员权限）
    """
    if not current_user:
        raise HTTPException(status_code=403, detail="Permission denied")
    users = await User.all()
    return users  # UserRead 会自动排除 hashed_password

@router.get("/user/{user_id}", response_model=UserReadSimple)
async def get_user(user_id: int, current_user=Depends(get_current_user)):
    print(f"id:{user_id}")
    """
    获取指定用户：
    - 管理员可查看任意用户
    - 普通用户只能查看自己
    """
    user = await _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 权限检查
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Permission denied")

    return user

# -----------------------
# 当前用户相关（资料更新 + 头像上传）
# -----------------------
@router.get("/users/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return UserRead.model_validate(current_user)

@router.put("/users/me", response_model=UserRead)
async def update_me(update: UserUpdate, current_user: User = Depends(get_current_user)):
    """更新当前用户资料（昵称、简介）"""
    if update.nickname is not None:
        current_user.nickname = update.nickname
    if update.bio is not None:
        current_user.bio = update.bio

    await current_user.save()
    return UserRead.model_validate(current_user)


@router.post("/users/me/avatar", response_model=UserRead) #TODO
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """上传头像（JPEG/PNG），保存到 static/avatars/ 并更新 avatar_url"""
    if file.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only JPEG or PNG allowed")

    os.makedirs(AVATAR_DIR, exist_ok=True)

    extension = ".jpg" if file.content_type == "image/jpeg" else ".png"
    filename = f"user_{current_user.id}{extension}"
    filepath = os.path.join(AVATAR_DIR, filename)

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    current_user.avatar_url = f"/static/avatars/{filename}" 
    await current_user.save()

    return UserRead.model_validate(current_user)


# -----------------------
# 邮箱验证 / 忘记密码 / 重置密码
# -----------------------
from fastapi import Query

@router.get("/verify/")
async def verify_email(token: str = Query(...)):
    """
    邮箱验证接口：
    token 的 scope 必须为 email_verify
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("scope") != "email_verify":
            raise HTTPException(status_code=400, detail="Invalid token scope")
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid token")

    user = await _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 更新数据库
    user.is_verified = True
    await user.save()

    return {"message": "邮箱验证成功"}


from fastapi import Body

@router.post("/forgot_password/")
async def forgot_password(email: str = Body(..., embed=True)):
    """
    忘记密码：向邮箱发送重置链接（模拟）
    """
    user = await _get_user_by_email(email)
    if not user:
        # 为安全起见，可返回 200，避免泄露邮箱是否存在
        raise HTTPException(status_code=404, detail="Email not found")

    send_reset_email(email, user.id)
    return {"message": "Password reset email sent"}


@router.post("/reset_password/")
async def reset_password(
    token: str = Body(..., embed=True),
    new_password: str = Body(..., embed=True)
):
    """
    重置密码接口
    body 示例：
    {
        "token": "...",
        "new_password": "..."
    }
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("scope") != "password_reset":
            raise HTTPException(status_code=400, detail="Invalid token scope")
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid token")

    user = await _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 更新密码
    user.hashed_password = hash_password(new_password)
    # user.hashed_password = new_password
    await user.save()

    return {"message": "Password reset successful"}
