from typing import Optional

from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    re_password: str

class UserRead(BaseModel):
    id: int
    email: EmailStr
    nickname: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str  # user / admin
    is_verified: bool

    model_config = {"from_attributes": True}  # ← 必须加

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    nickname: Optional[str] = None
    bio: Optional[str] = None



# new_user = {
#     "id": len(users) + 1,
#     "email": user.email,
#     "hashed_password": hash_password(user.password),
#     "nickname": None,
#     "bio": None,
#     "avatar_url": None,
#     "role": "user",         # 默认角色
#     "is_verified": False,   # 新用户需邮件验证
# }


