"""로컬 스토리지 파일 서빙 (개발용)"""

from pathlib import Path

from fastapi import APIRouter, UploadFile, HTTPException
from fastapi.responses import FileResponse

from app.services.s3_service import s3_service, LocalStorageService

router = APIRouter(prefix="/api/storage", tags=["storage"])


@router.put("/upload/{key:path}")
async def upload_file(key: str, file: UploadFile):
    if not isinstance(s3_service, LocalStorageService):
        raise HTTPException(400, "로컬 스토리지 모드가 아닙니다")
    data = await file.read()
    s3_service.save_upload(key, data)
    return {"key": key, "size": len(data)}


@router.post("/upload/{key:path}")
async def upload_file_post(key: str, file: UploadFile):
    return await upload_file(key, file)


@router.get("/files/{key:path}")
async def get_file(key: str):
    if not isinstance(s3_service, LocalStorageService):
        raise HTTPException(400, "로컬 스토리지 모드가 아닙니다")
    file_path = s3_service.get_file_path(key)
    if not file_path.exists():
        raise HTTPException(404, "파일을 찾을 수 없습니다")
    return FileResponse(str(file_path))
