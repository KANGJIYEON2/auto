"""PDF 서비스 요청/응답 스키마"""

from pydantic import BaseModel, Field


# ── 요청 스키마 ──────────────────────────────────────────

class PdfMergeRequest(BaseModel):
    """PDF 합치기 요청"""
    s3_keys: list[str] = Field(..., description="합칠 PDF 파일들의 S3 키 목록")
    output_name: str | None = Field(None, description="출력 파일명 (미지정 시 자동 생성)")


class PdfSplitRequest(BaseModel):
    """PDF 분리 요청"""
    s3_key: str = Field(..., description="분리할 PDF 파일의 S3 키")
    pages: str | None = Field(None, description="페이지 범위 (예: 1-3,5). 미지정 시 페이지별 분리")


class PdfWatermarkRequest(BaseModel):
    """PDF 워터마크 추가 요청"""
    s3_key: str = Field(..., description="대상 PDF 파일의 S3 키")
    text: str = Field(default="대외비", description="워터마크 텍스트")
    opacity: float = Field(default=0.15, ge=0.0, le=1.0, description="투명도 (0~1)")


class PdfExtractRequest(BaseModel):
    """PDF 페이지 추출 요청"""
    s3_key: str = Field(..., description="대상 PDF 파일의 S3 키")
    pages: str = Field(..., description="추출할 페이지 범위 (예: 1,3,5-7)")


class PdfInfoRequest(BaseModel):
    """PDF 정보 조회 요청"""
    s3_key: str = Field(..., description="대상 PDF 파일의 S3 키")


# ── 응답 스키마 ──────────────────────────────────────────

class PdfInfoResponse(BaseModel):
    """PDF 정보 응답"""
    filename: str = Field(..., description="파일명")
    page_count: int = Field(..., description="페이지 수")
    file_size: str = Field(..., description="파일 크기 (포맷된 문자열)")
    title: str | None = Field(None, description="PDF 제목")
    author: str | None = Field(None, description="작성자")
    creator: str | None = Field(None, description="생성기")


class PdfResultResponse(BaseModel):
    """PDF 처리 결과 응답"""
    file_id: int | None = Field(None, description="저장된 파일 ID")
    download_url: str = Field(..., description="다운로드 URL (presigned)")
    page_count: int | None = Field(None, description="결과 페이지 수")
    filename: str = Field(..., description="결과 파일명")
