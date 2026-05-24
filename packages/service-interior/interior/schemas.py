"""인테리어 마케팅 서비스 요청/응답 스키마"""

from datetime import datetime
from pydantic import BaseModel, Field


# ── 프로젝트 ─────────────────────────────────────────────

class ProjectCreateRequest(BaseModel):
    title: str = Field(..., max_length=200, description="프로젝트 제목 (예: 강남 30평 아파트 리모델링)")
    area_pyeong: float | None = Field(None, description="면적(평)")
    style: str | None = Field(None, max_length=50, description="스타일 (모던, 북유럽, 클래식 등)")
    region: str | None = Field(None, max_length=100, description="지역 (서울 강남구)")
    building_type: str | None = Field(None, max_length=50, description="건물 유형 (아파트, 빌라, 오피스텔 등)")
    duration_days: int | None = Field(None, description="시공 기간(일)")
    budget_range: str | None = Field(None, max_length=50, description="예산 범위 (3000-5000만원)")
    description: str | None = Field(None, description="자유 설명")


class ProjectUpdateRequest(BaseModel):
    title: str | None = Field(None, max_length=200)
    area_pyeong: float | None = None
    style: str | None = Field(None, max_length=50)
    region: str | None = Field(None, max_length=100)
    building_type: str | None = Field(None, max_length=50)
    duration_days: int | None = None
    budget_range: str | None = Field(None, max_length=50)
    description: str | None = None
    status: str | None = Field(None, max_length=20)


class ProjectResponse(BaseModel):
    id: int
    title: str
    area_pyeong: float | None = None
    style: str | None = None
    region: str | None = None
    building_type: str | None = None
    duration_days: int | None = None
    budget_range: str | None = None
    description: str | None = None
    status: str
    photo_count: int = 0
    content_count: int = 0
    has_portfolio: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int


# ── 사진 ─────────────────────────────────────────────────

class PhotoRegisterRequest(BaseModel):
    s3_key: str = Field(..., description="업로드된 파일의 S3 키")
    original_filename: str = Field(..., max_length=255, description="원본 파일명")
    photo_type: str = Field(..., description="사진 유형: before, after, progress")
    room_type: str | None = Field(None, max_length=50, description="공간 유형: 거실, 주방, 침실, 화장실 등")
    caption: str | None = Field(None, max_length=200, description="사진 설명")


class PhotoUpdateRequest(BaseModel):
    photo_type: str | None = Field(None, description="사진 유형")
    room_type: str | None = Field(None, max_length=50)
    caption: str | None = Field(None, max_length=200)
    sort_order: int | None = None


class PhotoResponse(BaseModel):
    id: int
    photo_type: str
    room_type: str | None = None
    sort_order: int
    caption: str | None = None
    original_filename: str
    enhancement_status: str
    original_url: str | None = None
    enhanced_url: str | None = None
    thumbnail_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UploadUrlResponse(BaseModel):
    upload_url: str = Field(..., description="presigned PUT URL")
    s3_key: str = Field(..., description="업로드 후 사용할 S3 키")


class BeforeAfterPair(BaseModel):
    room_type: str
    before: PhotoResponse | None = None
    after: PhotoResponse | None = None


# ── 콘텐츠 ───────────────────────────────────────────────

class BlogGenerateRequest(BaseModel):
    tone: str = Field(default="professional", description="글 톤: professional, friendly, luxurious")


class ContentResponse(BaseModel):
    id: int
    content_type: str
    title: str
    body_html: str
    body_text: str
    seo_keywords: str | None = None
    ai_model: str
    generation_status: str
    is_edited: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContentUpdateRequest(BaseModel):
    title: str | None = Field(None, max_length=200)
    body_html: str | None = None
    body_text: str | None = None


class CopyHtmlResponse(BaseModel):
    html: str = Field(..., description="네이버 에디터 호환 HTML")


# ── 포트폴리오 ───────────────────────────────────────────

class PortfolioCreateRequest(BaseModel):
    slug: str = Field(..., max_length=100, description="URL용 고유 슬러그")
    display_title: str | None = Field(None, max_length=200)
    display_description: str | None = None
    is_public: bool = Field(default=False)
    cover_photo_id: int | None = None


class PortfolioUpdateRequest(BaseModel):
    slug: str | None = Field(None, max_length=100)
    display_title: str | None = Field(None, max_length=200)
    display_description: str | None = None
    is_public: bool | None = None
    cover_photo_id: int | None = None


class PortfolioResponse(BaseModel):
    id: int
    slug: str
    is_public: bool
    display_title: str | None = None
    display_description: str | None = None
    cover_photo_id: int | None = None
    view_count: int
    created_at: datetime
    project: ProjectResponse
    photos: list[PhotoResponse] = []
    before_after_pairs: list[BeforeAfterPair] = []

    model_config = {"from_attributes": True}
