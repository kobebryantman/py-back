import os
from typing import Optional
import httpx
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from src.Mysql import User
from src.Router.userRouter import get_current_user
from src.Mysql.difySql import DifyApiKey

router = APIRouter()

UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class FileUploadResponse(BaseModel):
    id: str
    name: str
    size: int
    mime_type: str
    created_by: Optional[str] = None
    created_at: Optional[int] = None
    message: str

async def _get_api_key(api_key_id: Optional[int]) -> str:
    if api_key_id:
        api_key_obj = await DifyApiKey.get_or_none(id=api_key_id)
        if not api_key_obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API key not found"
            )
        if not api_key_obj.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="API key is not active"
            )
        return api_key_obj.api_key
    api_key_obj = await DifyApiKey.filter(is_active=True).first()
    if not api_key_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active API key found"
        )
    return api_key_obj.api_key


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    api_key_id: Optional[int] = None,
    user: User = Depends(get_current_user)
):
    try:
        file_content = await file.read()
        file_size = len(file_content)
        
        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="文件内容为空"
            )
        api_key = await _get_api_key(api_key_id)
        category = "image" if (file.content_type or "").startswith("image/") else "document"

        client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=60.0
        )
        try:
            response = await client.post(
                "http://localhost/v1/files/upload",
                data={"user": str(user.id), "category": category},
                files={"file": (file.filename or "upload.bin", file_content, file.content_type or "application/octet-stream")}
            )
            response.raise_for_status()
            result = response.json()
        finally:
            await client.aclose()

        return FileUploadResponse(
            id=result.get("id"),
            name=result.get("name") or (file.filename or "file"),
            size=result.get("size") or file_size,
            mime_type=result.get("mime_type") or (file.content_type or "application/octet-stream"),
            created_by=result.get("created_by"),
            created_at=result.get("created_at"),
            message="文件上传成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件上传失败: {str(e)}"
        )


@router.get("/download/{filename}")
async def download_file(filename: str, user: User = Depends(get_current_user)):
    """
    下载文件接口
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )


@router.delete("/delete/{filename}")
async def delete_file(filename: str, user: User = Depends(get_current_user)):
    """
    删除文件接口
    """
    file_path = os.path.join(UPLOAD_DIR, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    try:
        os.remove(file_path)
        return {"message": "文件删除成功"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文件删除失败: {str(e)}"
        )


@router.get("/list")
async def list_files(user: User = Depends(get_current_user)):
    """
    列出所有已上传的文件
    """
    try:
        files = []
        for filename in os.listdir(UPLOAD_DIR):
            file_path = os.path.join(UPLOAD_DIR, filename)
            if os.path.isfile(file_path):
                file_stat = os.stat(file_path)
                files.append({
                    "filename": filename,
                    "file_size": file_stat.st_size,
                    "created_time": file_stat.st_ctime
                })
        
        return {
            "total": len(files),
            "files": files
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文件列表失败: {str(e)}"
        )
