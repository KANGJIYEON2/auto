"""
PDF 서비스 계층

S3에서 파일 다운로드 → tool.py 함수 호출 → 결과 S3 업로드 → presigned URL 반환.
"""

import sys
import tempfile
import shutil
import uuid
from pathlib import Path
from datetime import datetime

# 백엔드 공용 S3 서비스 임포트
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.services.s3_service import s3_service

from .tool import merge_pdfs, split_pdf, add_watermark, extract_pages, pdf_info


def _s3_key_to_filename(s3_key: str) -> str:
    """S3 키에서 파일명 추출"""
    return s3_key.rsplit("/", 1)[-1]


def _upload_and_get_url(local_path: Path, user_id: int | None, prefix: str = "pdf-result") -> dict:
    """로컬 파일을 S3에 업로드하고 presigned URL 반환

    Returns:
        {"download_url": str, "filename": str, "s3_key": str}
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    s3_key = f"{prefix}/{user_id or 'anonymous'}/{timestamp}_{unique_id}/{local_path.name}"

    s3_service.upload_file(str(local_path), s3_key)
    download_url = s3_service.generate_presigned_url(s3_key)

    return {
        "download_url": download_url,
        "filename": local_path.name,
        "s3_key": s3_key,
    }


# ── 합치기 ────────────────────────────────────────────────

def merge(s3_keys: list[str], output_name: str | None, user_id: int | None) -> dict:
    """여러 PDF를 합쳐서 S3에 업로드

    Args:
        s3_keys: S3 파일 키 목록
        output_name: 결과 파일명 (없으면 자동 생성)
        user_id: 사용자 ID

    Returns:
        download_url, page_count, filename 포함 딕셔너리
    """
    tmp_dir = tempfile.mkdtemp(prefix="pdf_merge_")
    try:
        # S3에서 파일 다운로드
        local_files: list[Path] = []
        for key in s3_keys:
            filename = _s3_key_to_filename(key)
            local_path = Path(tmp_dir) / filename
            s3_service.download_file(key, str(local_path))
            local_files.append(local_path)

        # 출력 파일명 결정
        if not output_name:
            output_name = f"merged_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        if not output_name.endswith(".pdf"):
            output_name += ".pdf"

        output_path = Path(tmp_dir) / output_name
        page_count = merge_pdfs(local_files, output_path)

        # S3 업로드 및 URL 생성
        result = _upload_and_get_url(output_path, user_id)
        result["page_count"] = page_count
        return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ── 분리 ──────────────────────────────────────────────────

def split(s3_key: str, pages: str | None, user_id: int | None) -> dict:
    """PDF를 분리하여 S3에 업로드

    Args:
        s3_key: 원본 파일 S3 키
        pages: 페이지 범위 (None이면 페이지별 분리)
        user_id: 사용자 ID

    Returns:
        download_url, filename 포함 딕셔너리 (분리 결과 zip 또는 단일 파일)
    """
    tmp_dir = tempfile.mkdtemp(prefix="pdf_split_")
    try:
        # S3에서 다운로드
        filename = _s3_key_to_filename(s3_key)
        input_path = Path(tmp_dir) / filename
        s3_service.download_file(s3_key, str(input_path))

        output_dir = Path(tmp_dir) / "output"
        result_files = split_pdf(input_path, pages, output_dir)

        if len(result_files) == 1:
            # 단일 파일이면 그대로 업로드
            result = _upload_and_get_url(result_files[0], user_id)
            from .tool import pdf_info as _pdf_info
            info = _pdf_info(result_files[0])
            result["page_count"] = info["page_count"]
            return result
        else:
            # 여러 파일이면 zip으로 묶어서 업로드
            zip_name = f"{input_path.stem}_분리"
            zip_path = Path(tmp_dir) / zip_name
            shutil.make_archive(str(zip_path), "zip", str(output_dir))

            zip_file = Path(f"{zip_path}.zip")
            result = _upload_and_get_url(zip_file, user_id)
            result["page_count"] = len(result_files)
            return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ── 워터마크 ──────────────────────────────────────────────

def watermark(s3_key: str, text: str, opacity: float, user_id: int | None) -> dict:
    """PDF에 워터마크를 추가하여 S3에 업로드

    Args:
        s3_key: 원본 파일 S3 키
        text: 워터마크 텍스트
        opacity: 투명도
        user_id: 사용자 ID

    Returns:
        download_url, page_count, filename 포함 딕셔너리
    """
    tmp_dir = tempfile.mkdtemp(prefix="pdf_wm_")
    try:
        # S3에서 다운로드
        filename = _s3_key_to_filename(s3_key)
        input_path = Path(tmp_dir) / filename

        s3_service.download_file(s3_key, str(input_path))

        # 워터마크 추가
        stem = input_path.stem
        output_path = Path(tmp_dir) / f"{stem}_watermark.pdf"
        add_watermark(input_path, text, output_path, opacity)

        # S3 업로드 및 URL 생성
        from .tool import pdf_info as _pdf_info
        info = _pdf_info(output_path)

        result = _upload_and_get_url(output_path, user_id)
        result["page_count"] = info["page_count"]
        return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ── 페이지 추출 ───────────────────────────────────────────

def extract(s3_key: str, pages: str, user_id: int | None) -> dict:
    """PDF에서 특정 페이지를 추출하여 S3에 업로드

    Args:
        s3_key: 원본 파일 S3 키
        pages: 추출할 페이지 범위
        user_id: 사용자 ID

    Returns:
        download_url, page_count, filename 포함 딕셔너리
    """
    tmp_dir = tempfile.mkdtemp(prefix="pdf_extract_")
    try:
        # S3에서 다운로드
        filename = _s3_key_to_filename(s3_key)
        input_path = Path(tmp_dir) / filename
        s3_service.download_file(s3_key, str(input_path))

        # 페이지 추출
        stem = input_path.stem
        output_path = Path(tmp_dir) / f"{stem}_extracted.pdf"
        page_count = extract_pages(input_path, pages, output_path)

        # S3 업로드 및 URL 생성
        result = _upload_and_get_url(output_path, user_id)
        result["page_count"] = page_count
        return result
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ── 정보 조회 ─────────────────────────────────────────────

def info(s3_key: str) -> dict:
    """S3에 있는 PDF의 메타데이터 조회

    Args:
        s3_key: PDF 파일 S3 키

    Returns:
        filename, page_count, file_size, title, author, creator 포함 딕셔너리
    """
    tmp_dir = tempfile.mkdtemp(prefix="pdf_info_")
    try:
        filename = _s3_key_to_filename(s3_key)
        input_path = Path(tmp_dir) / filename
        s3_service.download_file(s3_key, str(input_path))

        return pdf_info(input_path)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
