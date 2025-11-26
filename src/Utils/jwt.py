# /app/core/auth.py
from typing import Optional
from fastapi.security import OAuth2PasswordBearer
from datetime import datetime, timedelta
from jose import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# JWT 配置
SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Argon2 哈希器
pwd_context = PasswordHasher()

# OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login/")  # 登录 URL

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
# 测试
# -------------------------------
# if __name__ == "__main__":
#     pwd = "Str123!"
#     hashed = hash_password(pwd)
#     print("原始密码:", pwd)
#     print("哈希密码:", hashed)
#     print("验证密码:", verify_password(pwd, hashed))
