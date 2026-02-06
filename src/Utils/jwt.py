# /app/core/auth.py
from typing import Optional
from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status
from datetime import datetime, timedelta
from jose import jwt, JWTError
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from ..Mysql.userSql import User

# JWT 配置
SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Argon2 哈希器
pwd_context = PasswordHasher()

# OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")  # 登录 URL

# -------------------------------
# 密码处理
# -------------------------------
def hash_password(password: str) -> str:
    """生成密码 hash"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    try:
        return pwd_context.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False

# -------------------------------
# JWT 处理
# -------------------------------
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """生成 JWT"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# -------------------------------
# 依赖注入：获取当前用户
# -------------------------------
async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """
    从 JWT Token 中获取当前登录用户
    用作 FastAPI 的依赖注入
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # 解码 JWT
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        
        if user_id is None:
            raise credentials_exception
            
    except JWTError:
        raise credentials_exception
    
    # 查询用户
    user = await User.get_or_none(id=int(user_id))
    if user is None:
        raise credentials_exception
        
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """获取当前活跃用户（可扩展验证用户是否被禁用等）"""
    return current_user

# -------------------------------
# 测试
# -------------------------------
# if __name__ == "__main__":
#     pwd = "Str123!"
#     hashed = hash_password(pwd)
#     print("原始密码:", pwd)
#     print("哈希密码:", hashed)
#     print("验证密码:", verify_password(pwd, hashed))
