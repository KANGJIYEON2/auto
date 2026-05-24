import uuid
import shutil
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.config import settings


class LocalStorageService:
    """S3 대신 로컬 파일시스템을 사용하는 개발용 스토리지"""

    def __init__(self):
        self.bucket = "local-storage"
        self.base_dir = Path(__file__).resolve().parents[2] / "storage"
        self.base_dir.mkdir(exist_ok=True)
        # boto3 호환 인터페이스 (service.py에서 self.s3 사용하는 부분 대응)
        self.s3 = self

    def _key_to_path(self, key: str) -> Path:
        path = self.base_dir / key
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def generate_upload_url(
        self, user_id: int, filename: str, content_type: str, max_size: int = 50 * 1024 * 1024
    ) -> dict:
        ext = Path(filename).suffix
        today = datetime.now().strftime("%Y-%m-%d")
        key = f"uploads/{user_id}/{today}/{uuid.uuid4()}{ext}"
        return {"url": f"/api/storage/upload/{key}", "fields": {}, "s3_key": key}

    def generate_download_url(self, key: str, filename: str = "", expires_in: int = 3600) -> str:
        return f"/api/storage/files/{key}"

    def generate_presigned_url(self, operation: str, Params: dict = None, ExpiresIn: int = 3600) -> str:
        if Params and "Key" in Params:
            return f"/api/storage/upload/{Params['Key']}"
        return "/api/storage/upload/unknown"

    def download_file(self, bucket: str, key: str, local_path: str) -> None:
        src = self._key_to_path(key)
        if not src.exists():
            raise FileNotFoundError(f"파일이 존재하지 않습니다: {key}")
        shutil.copy2(str(src), local_path)

    def download_to_temp(self, key: str, suffix: str = "") -> Path:
        tmp = NamedTemporaryFile(suffix=suffix, delete=False)
        src = self._key_to_path(key)
        if not src.exists():
            raise FileNotFoundError(f"파일이 존재하지 않습니다: {key}")
        shutil.copy2(str(src), tmp.name)
        return Path(tmp.name)

    def upload_file(self, local_path: str, bucket: str, key: str, ExtraArgs: dict = None) -> None:
        dst = self._key_to_path(key)
        shutil.copy2(local_path, str(dst))

    def upload_from_path(self, local_path: Path, key: str, content_type: str = "application/octet-stream") -> str:
        dst = self._key_to_path(key)
        shutil.copy2(str(local_path), str(dst))
        return key

    def delete(self, key: str):
        path = self._key_to_path(key)
        if path.exists():
            path.unlink()

    def delete_object(self, Bucket: str = "", Key: str = ""):
        self.delete(Key)

    def save_upload(self, key: str, data: bytes) -> None:
        path = self._key_to_path(key)
        path.write_bytes(data)

    def get_file_path(self, key: str) -> Path:
        return self._key_to_path(key)


class S3Service:
    def __init__(self):
        self.bucket = settings.S3_BUCKET
        import boto3
        from botocore.config import Config
        self.s3 = boto3.client(
            "s3",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
            config=Config(signature_version="s3v4"),
        )

    def generate_upload_url(
        self, user_id: int, filename: str, content_type: str, max_size: int = 50 * 1024 * 1024
    ) -> dict:
        ext = Path(filename).suffix
        today = datetime.now().strftime("%Y-%m-%d")
        key = f"uploads/{user_id}/{today}/{uuid.uuid4()}{ext}"
        presigned = self.s3.generate_presigned_post(
            Bucket=self.bucket,
            Key=key,
            Fields={"Content-Type": content_type},
            Conditions=[
                {"Content-Type": content_type},
                ["content-length-range", 1, max_size],
            ],
            ExpiresIn=600,
        )
        return {"url": presigned["url"], "fields": presigned["fields"], "s3_key": key}

    def generate_download_url(self, key: str, filename: str, expires_in: int = 3600) -> str:
        return self.s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=expires_in,
        )

    def download_to_temp(self, key: str, suffix: str = "") -> Path:
        tmp = NamedTemporaryFile(suffix=suffix, delete=False)
        self.s3.download_file(self.bucket, key, tmp.name)
        return Path(tmp.name)

    def upload_from_path(self, local_path: Path, key: str, content_type: str = "application/octet-stream") -> str:
        self.s3.upload_file(str(local_path), self.bucket, key, ExtraArgs={"ContentType": content_type})
        return key

    def delete(self, key: str):
        self.s3.delete_object(Bucket=self.bucket, Key=key)


# AWS 키가 없으면 로컬 스토리지 사용
if settings.AWS_ACCESS_KEY_ID:
    s3_service = S3Service()
else:
    s3_service = LocalStorageService()
