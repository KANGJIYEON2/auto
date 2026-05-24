"""
인테리어 마케팅 서비스 FastAPI 라우터
"""

import sys
from pathlib import Path

# 백엔드 공용 의존성 임포트
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.dependencies import get_current_user
from app.database import get_db

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .schemas import (
    ProjectCreateRequest, ProjectUpdateRequest, ProjectResponse, ProjectListResponse,
    PhotoRegisterRequest, PhotoUpdateRequest, PhotoResponse, UploadUrlResponse,
    BlogGenerateRequest, ContentResponse, ContentUpdateRequest, CopyHtmlResponse,
    PortfolioCreateRequest, PortfolioUpdateRequest, PortfolioResponse,
    BeforeAfterPair,
)
from . import service

router = APIRouter(tags=["인테리어 마케팅"])


# ── 프로젝트 CRUD ────────────────────────────────────────

@router.post("/projects", response_model=ProjectResponse, summary="프로젝트 생성")
async def create_project(
    req: ProjectCreateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = service.create_project(db, user.id, req.model_dump(exclude_none=True))
    return _project_to_response(db, project)


@router.get("/projects", response_model=ProjectListResponse, summary="프로젝트 목록")
async def list_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items, total = service.get_projects(db, user.id, skip, limit)
    return ProjectListResponse(
        items=[_project_to_response(db, p) for p in items],
        total=total,
    )


@router.get("/projects/{project_id}", response_model=ProjectResponse, summary="프로젝트 상세")
async def get_project(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = service.get_project(db, user.id, project_id)
        return _project_to_response(db, project)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/projects/{project_id}", response_model=ProjectResponse, summary="프로젝트 수정")
async def update_project(
    project_id: int,
    req: ProjectUpdateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        project = service.update_project(db, user.id, project_id, req.model_dump(exclude_none=True))
        return _project_to_response(db, project)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/projects/{project_id}", summary="프로젝트 삭제")
async def delete_project(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        service.delete_project(db, user.id, project_id)
        return {"message": "삭제되었습니다"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── 사진 관리 ────────────────────────────────────────────

@router.post("/projects/{project_id}/photos/upload-url", response_model=UploadUrlResponse, summary="사진 업로드 URL 발급")
async def get_upload_url(
    project_id: int,
    filename: str = Query(..., description="파일명"),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)  # 소유권 확인
    result = service.generate_upload_url(user.id, project_id, filename)
    return UploadUrlResponse(**result)


@router.post("/projects/{project_id}/photos", response_model=PhotoResponse, summary="사진 등록")
async def register_photo(
    project_id: int,
    req: PhotoRegisterRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    photo = service.register_photo(db, project_id, req.model_dump())
    return service.enrich_photo_urls(photo)


@router.get("/projects/{project_id}/photos", response_model=list[PhotoResponse], summary="사진 목록")
async def list_photos(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    photos = service.get_photos(db, project_id)
    return [service.enrich_photo_urls(p) for p in photos]


@router.put("/projects/{project_id}/photos/{photo_id}", response_model=PhotoResponse, summary="사진 수정")
async def update_photo(
    project_id: int,
    photo_id: int,
    req: PhotoUpdateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        photo = service.update_photo(db, photo_id, project_id, req.model_dump(exclude_none=True))
        return service.enrich_photo_urls(photo)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/projects/{project_id}/photos/{photo_id}", summary="사진 삭제")
async def delete_photo(
    project_id: int,
    photo_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        service.delete_photo(db, photo_id, project_id)
        return {"message": "삭제되었습니다"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/projects/{project_id}/photos/{photo_id}/enhance", response_model=PhotoResponse, summary="사진 AI 보정")
async def enhance_photo(
    project_id: int,
    photo_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        photo = service.enhance_single_photo(db, photo_id, project_id, user.id)
        return service.enrich_photo_urls(photo)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"보정 실패: {e}")


@router.post("/projects/{project_id}/photos/enhance-all", response_model=list[PhotoResponse], summary="전체 사진 일괄 보정")
async def enhance_all_photos(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    photos = service.enhance_all_photos(db, project_id, user.id)
    return [service.enrich_photo_urls(p) for p in photos]


@router.get("/projects/{project_id}/photos/before-after", response_model=list[BeforeAfterPair], summary="Before/After 매칭")
async def get_before_after(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    pairs = service.get_before_after_pairs(db, project_id)
    return [
        BeforeAfterPair(
            room_type=pair["room_type"],
            before=service.enrich_photo_urls(pair["before"]) if pair.get("before") else None,
            after=service.enrich_photo_urls(pair["after"]) if pair.get("after") else None,
        )
        for pair in pairs
    ]


# ── 콘텐츠 (AI 블로그) ──────────────────────────────────

@router.post("/projects/{project_id}/generate-blog", response_model=ContentResponse, summary="AI 블로그 글 생성")
async def generate_blog(
    project_id: int,
    req: BlogGenerateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        content = service.generate_blog(db, project_id, user.id, req.tone)
        return content
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"블로그 생성 실패: {e}")


@router.get("/projects/{project_id}/contents", response_model=list[ContentResponse], summary="콘텐츠 목록")
async def list_contents(
    project_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    return service.get_contents(db, project_id)


@router.get("/projects/{project_id}/contents/{content_id}", response_model=ContentResponse, summary="콘텐츠 상세")
async def get_content(
    project_id: int,
    content_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        return service.get_content(db, content_id, project_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/projects/{project_id}/contents/{content_id}", response_model=ContentResponse, summary="콘텐츠 수정")
async def update_content(
    project_id: int,
    content_id: int,
    req: ContentUpdateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        return service.update_content(db, content_id, project_id, req.model_dump(exclude_none=True))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/projects/{project_id}/contents/{content_id}", summary="콘텐츠 삭제")
async def delete_content(
    project_id: int,
    content_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        service.delete_content(db, content_id, project_id)
        return {"message": "삭제되었습니다"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/projects/{project_id}/contents/{content_id}/copy-html", response_model=CopyHtmlResponse, summary="복사용 HTML")
async def get_copy_html(
    project_id: int,
    content_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service.get_project(db, user.id, project_id)
    try:
        html = service.get_copy_html(db, content_id, project_id)
        return CopyHtmlResponse(html=html)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── 포트폴리오 ───────────────────────────────────────────

@router.post("/projects/{project_id}/portfolio", summary="포트폴리오 생성")
async def create_portfolio(
    project_id: int,
    req: PortfolioCreateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        portfolio = service.create_portfolio(db, project_id, user.id, req.model_dump(exclude_none=True))
        return {"id": portfolio.id, "slug": portfolio.slug, "message": "포트폴리오가 생성되었습니다"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put("/projects/{project_id}/portfolio", summary="포트폴리오 수정")
async def update_portfolio(
    project_id: int,
    req: PortfolioUpdateRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        portfolio = service.update_portfolio(db, project_id, user.id, req.model_dump(exclude_none=True))
        return {"id": portfolio.id, "slug": portfolio.slug, "message": "수정되었습니다"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


# 공개 포트폴리오 (인증 불필요)
@router.get("/portfolio/{slug}", summary="공개 포트폴리오 조회")
async def get_public_portfolio(
    slug: str,
    db: Session = Depends(get_db),
):
    try:
        return service.get_public_portfolio(db, slug)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── 헬퍼 ─────────────────────────────────────────────────

def _project_to_response(db: Session, project) -> ProjectResponse:
    from app.models.project_photo import ProjectPhoto
    from app.models.generated_content import GeneratedContent
    from app.models.portfolio import Portfolio

    photo_count = db.query(ProjectPhoto).filter(ProjectPhoto.project_id == project.id).count()
    content_count = db.query(GeneratedContent).filter(GeneratedContent.project_id == project.id).count()
    has_portfolio = db.query(Portfolio).filter(Portfolio.project_id == project.id).first() is not None

    return ProjectResponse(
        id=project.id,
        title=project.title,
        area_pyeong=project.area_pyeong,
        style=project.style,
        region=project.region,
        building_type=project.building_type,
        duration_days=project.duration_days,
        budget_range=project.budget_range,
        description=project.description,
        status=project.status,
        photo_count=photo_count,
        content_count=content_count,
        has_portfolio=has_portfolio,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )
