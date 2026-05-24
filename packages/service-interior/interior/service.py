"""
인테리어 마케팅 서비스 계층

DB CRUD + S3 파일 관리 + tool 함수 호출.
"""

import sys
import json
import tempfile
import shutil
import uuid
from pathlib import Path
from datetime import datetime

# 백엔드 공용 모듈 임포트
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.services.s3_service import s3_service
from app.models.interior_project import InteriorProject
from app.models.project_photo import ProjectPhoto
from app.models.generated_content import GeneratedContent
from app.models.portfolio import Portfolio

from sqlalchemy.orm import Session
from sqlalchemy import func


# ── S3 유틸 (s3_service 메서드명에 맞춤) ────────────────

def _s3_prefix(user_id: int, project_id: int) -> str:
    return f"interior/{user_id}/{project_id}"


def _generate_s3_key(user_id: int, project_id: int, category: str, filename: str) -> str:
    unique_id = uuid.uuid4().hex[:8]
    ext = Path(filename).suffix
    return f"{_s3_prefix(user_id, project_id)}/{category}/{unique_id}{ext}"


def _get_presigned_url(s3_key: str | None) -> str | None:
    if not s3_key:
        return None
    try:
        return s3_service.generate_download_url(s3_key, s3_key.rsplit("/", 1)[-1], expires_in=604800)
    except Exception:
        return None


def _download_file(s3_key: str, local_path: str) -> None:
    s3_service.s3.download_file(s3_service.bucket, s3_key, local_path)


def _upload_file(local_path: str, s3_key: str) -> None:
    s3_service.upload_from_path(Path(local_path), s3_key)


def _delete_file(s3_key: str) -> None:
    s3_service.delete(s3_key)


# ── 프로젝트 CRUD ────────────────────────────────────────

def create_project(db: Session, user_id: int, data: dict) -> InteriorProject:
    project = InteriorProject(user_id=user_id, **data)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def get_projects(db: Session, user_id: int, skip: int = 0, limit: int = 20) -> tuple[list[InteriorProject], int]:
    query = db.query(InteriorProject).filter(InteriorProject.user_id == user_id)
    total = query.count()
    items = query.order_by(InteriorProject.updated_at.desc()).offset(skip).limit(limit).all()
    return items, total


def get_project(db: Session, user_id: int, project_id: int) -> InteriorProject:
    project = db.query(InteriorProject).filter(
        InteriorProject.id == project_id,
        InteriorProject.user_id == user_id,
    ).first()
    if not project:
        raise FileNotFoundError(f"프로젝트를 찾을 수 없습니다: {project_id}")
    return project


def update_project(db: Session, user_id: int, project_id: int, data: dict) -> InteriorProject:
    project = get_project(db, user_id, project_id)
    for key, value in data.items():
        if value is not None:
            setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, user_id: int, project_id: int) -> None:
    project = get_project(db, user_id, project_id)
    # S3 파일 정리 (각 사진의 S3 키를 개별 삭제)
    for photo in project.photos:
        for key in [photo.s3_key_original, photo.s3_key_enhanced, photo.s3_key_thumbnail]:
            if key:
                try:
                    _delete_file(key)
                except Exception:
                    pass
    db.delete(project)
    db.commit()


# ── 사진 관리 ────────────────────────────────────────────

def generate_upload_url(user_id: int, project_id: int, filename: str) -> dict:
    s3_key = _generate_s3_key(user_id, project_id, "original", filename)
    # presigned PUT URL 생성
    upload_url = s3_service.s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": s3_service.bucket, "Key": s3_key},
        ExpiresIn=600,
    )
    return {"upload_url": upload_url, "s3_key": s3_key}


def register_photo(db: Session, project_id: int, data: dict) -> ProjectPhoto:
    photo = ProjectPhoto(project_id=project_id, **data)
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return photo


def get_photos(db: Session, project_id: int) -> list[ProjectPhoto]:
    return (
        db.query(ProjectPhoto)
        .filter(ProjectPhoto.project_id == project_id)
        .order_by(ProjectPhoto.sort_order, ProjectPhoto.created_at)
        .all()
    )


def update_photo(db: Session, photo_id: int, project_id: int, data: dict) -> ProjectPhoto:
    photo = db.query(ProjectPhoto).filter(
        ProjectPhoto.id == photo_id,
        ProjectPhoto.project_id == project_id,
    ).first()
    if not photo:
        raise FileNotFoundError(f"사진을 찾을 수 없습니다: {photo_id}")
    for key, value in data.items():
        if value is not None:
            setattr(photo, key, value)
    db.commit()
    db.refresh(photo)
    return photo


def delete_photo(db: Session, photo_id: int, project_id: int) -> None:
    photo = db.query(ProjectPhoto).filter(
        ProjectPhoto.id == photo_id,
        ProjectPhoto.project_id == project_id,
    ).first()
    if not photo:
        raise FileNotFoundError(f"사진을 찾을 수 없습니다: {photo_id}")
    # S3 파일 삭제
    for key in [photo.s3_key_original, photo.s3_key_enhanced, photo.s3_key_thumbnail]:
        if key:
            try:
                _delete_file(key)
            except Exception:
                pass
    db.delete(photo)
    db.commit()


def enhance_single_photo(db: Session, photo_id: int, project_id: int, user_id: int) -> ProjectPhoto:
    from .tool_image import enhance_photo, create_thumbnail

    photo = db.query(ProjectPhoto).filter(
        ProjectPhoto.id == photo_id,
        ProjectPhoto.project_id == project_id,
    ).first()
    if not photo:
        raise FileNotFoundError(f"사진을 찾을 수 없습니다: {photo_id}")

    photo.enhancement_status = "processing"
    db.commit()

    tmp_dir = tempfile.mkdtemp(prefix="interior_enhance_")
    try:
        # S3에서 원본 다운로드
        original_path = Path(tmp_dir) / "original.jpg"
        _download_file(photo.s3_key_original, str(original_path))

        # 보정
        enhanced_path = Path(tmp_dir) / "enhanced.jpg"
        params = enhance_photo(str(original_path), str(enhanced_path))

        # 썸네일
        thumbnail_path = Path(tmp_dir) / "thumbnail.jpg"
        create_thumbnail(str(enhanced_path), str(thumbnail_path))

        # S3 업로드
        enhanced_key = _generate_s3_key(user_id, project_id, "enhanced", photo.original_filename)
        thumbnail_key = _generate_s3_key(user_id, project_id, "thumbnail", photo.original_filename)
        _upload_file(str(enhanced_path), enhanced_key)
        _upload_file(str(thumbnail_path), thumbnail_key)

        # DB 업데이트
        photo.s3_key_enhanced = enhanced_key
        photo.s3_key_thumbnail = thumbnail_key
        photo.enhancement_status = "done"
        photo.enhancement_params = json.dumps(params, ensure_ascii=False)
        db.commit()
        db.refresh(photo)
        return photo
    except Exception as e:
        photo.enhancement_status = "failed"
        db.commit()
        raise e
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def enhance_all_photos(db: Session, project_id: int, user_id: int) -> list[ProjectPhoto]:
    photos = db.query(ProjectPhoto).filter(
        ProjectPhoto.project_id == project_id,
        ProjectPhoto.enhancement_status.in_(["pending", "failed"]),
    ).all()
    results = []
    for photo in photos:
        try:
            result = enhance_single_photo(db, photo.id, project_id, user_id)
            results.append(result)
        except Exception:
            results.append(photo)
    return results


def get_before_after_pairs(db: Session, project_id: int) -> list[dict]:
    photos = get_photos(db, project_id)
    rooms: dict[str, dict] = {}
    for photo in photos:
        if not photo.room_type or photo.photo_type not in ("before", "after"):
            continue
        if photo.room_type not in rooms:
            rooms[photo.room_type] = {"room_type": photo.room_type}
        rooms[photo.room_type][photo.photo_type] = photo
    return list(rooms.values())


def enrich_photo_urls(photo: ProjectPhoto) -> dict:
    data = {
        "id": photo.id,
        "photo_type": photo.photo_type,
        "room_type": photo.room_type,
        "sort_order": photo.sort_order,
        "caption": photo.caption,
        "original_filename": photo.original_filename,
        "enhancement_status": photo.enhancement_status,
        "original_url": _get_presigned_url(photo.s3_key_original),
        "enhanced_url": _get_presigned_url(photo.s3_key_enhanced),
        "thumbnail_url": _get_presigned_url(photo.s3_key_thumbnail),
        "created_at": photo.created_at,
    }
    return data


# ── 콘텐츠 생성 ──────────────────────────────────────────

def generate_blog(db: Session, project_id: int, user_id: int, tone: str = "professional") -> GeneratedContent:
    from .tool_content import generate_blog_post

    project = get_project(db, user_id, project_id)
    photos = get_photos(db, project_id)

    # after 사진 위주로 최대 6장 선택
    after_photos = [p for p in photos if p.photo_type == "after"]
    if not after_photos:
        after_photos = photos[:6]
    else:
        after_photos = after_photos[:6]

    # 사진을 base64로 변환
    import base64
    photo_data = []
    tmp_dir = tempfile.mkdtemp(prefix="interior_blog_")
    try:
        for photo in after_photos:
            s3_key = photo.s3_key_enhanced or photo.s3_key_original
            local_path = Path(tmp_dir) / f"{photo.id}.jpg"
            _download_file(s3_key, str(local_path))
            with open(local_path, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode()
            photo_data.append({
                "room_type": photo.room_type or "기타",
                "photo_type": photo.photo_type,
                "image_base64": img_b64,
            })

        project_info = {
            "title": project.title,
            "area_pyeong": project.area_pyeong,
            "style": project.style,
            "region": project.region,
            "building_type": project.building_type,
            "duration_days": project.duration_days,
            "budget_range": project.budget_range,
            "description": project.description,
        }

        result = generate_blog_post(project_info, photo_data, tone)

        content = GeneratedContent(
            project_id=project_id,
            content_type="blog",
            title=result["title"],
            body_html=result["body_html"],
            body_text=result["body_text"],
            seo_keywords=json.dumps(result.get("seo_keywords", []), ensure_ascii=False),
            ai_model=result["model_used"],
            generation_status="done",
        )
        db.add(content)
        db.commit()
        db.refresh(content)
        return content
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def get_contents(db: Session, project_id: int) -> list[GeneratedContent]:
    return (
        db.query(GeneratedContent)
        .filter(GeneratedContent.project_id == project_id)
        .order_by(GeneratedContent.created_at.desc())
        .all()
    )


def get_content(db: Session, content_id: int, project_id: int) -> GeneratedContent:
    content = db.query(GeneratedContent).filter(
        GeneratedContent.id == content_id,
        GeneratedContent.project_id == project_id,
    ).first()
    if not content:
        raise FileNotFoundError(f"콘텐츠를 찾을 수 없습니다: {content_id}")
    return content


def update_content(db: Session, content_id: int, project_id: int, data: dict) -> GeneratedContent:
    content = get_content(db, content_id, project_id)
    for key, value in data.items():
        if value is not None:
            setattr(content, key, value)
    content.is_edited = True
    db.commit()
    db.refresh(content)
    return content


def delete_content(db: Session, content_id: int, project_id: int) -> None:
    content = get_content(db, content_id, project_id)
    db.delete(content)
    db.commit()


def get_copy_html(db: Session, content_id: int, project_id: int) -> str:
    from .tool_content import generate_naver_html

    content = get_content(db, content_id, project_id)
    photos = get_photos(db, project_id)

    # 사진 presigned URL 생성
    photo_urls = []
    for photo in photos:
        if photo.photo_type == "after":
            url = _get_presigned_url(photo.s3_key_enhanced or photo.s3_key_original)
            if url:
                photo_urls.append(url)

    return generate_naver_html(content.title, content.body_html, photo_urls)


# ── 포트폴리오 ───────────────────────────────────────────

def create_portfolio(db: Session, project_id: int, user_id: int, data: dict) -> Portfolio:
    # 프로젝트 소유권 확인
    get_project(db, user_id, project_id)
    # slug 중복 확인
    existing = db.query(Portfolio).filter(Portfolio.slug == data["slug"]).first()
    if existing:
        raise ValueError(f"이미 사용 중인 슬러그입니다: {data['slug']}")
    portfolio = Portfolio(project_id=project_id, **data)
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio


def update_portfolio(db: Session, project_id: int, user_id: int, data: dict) -> Portfolio:
    get_project(db, user_id, project_id)
    portfolio = db.query(Portfolio).filter(Portfolio.project_id == project_id).first()
    if not portfolio:
        raise FileNotFoundError("포트폴리오를 찾을 수 없습니다")
    if "slug" in data and data["slug"] and data["slug"] != portfolio.slug:
        existing = db.query(Portfolio).filter(Portfolio.slug == data["slug"]).first()
        if existing:
            raise ValueError(f"이미 사용 중인 슬러그입니다: {data['slug']}")
    for key, value in data.items():
        if value is not None:
            setattr(portfolio, key, value)
    db.commit()
    db.refresh(portfolio)
    return portfolio


def get_public_portfolio(db: Session, slug: str) -> dict:
    portfolio = db.query(Portfolio).filter(Portfolio.slug == slug).first()
    if not portfolio or not portfolio.is_public:
        raise FileNotFoundError("포트폴리오를 찾을 수 없습니다")
    # 조회수 증가
    portfolio.view_count += 1
    db.commit()

    project = portfolio.project
    photos = get_photos(db, project.id)
    pairs = get_before_after_pairs(db, project.id)

    return {
        "portfolio": portfolio,
        "project": project,
        "photos": [enrich_photo_urls(p) for p in photos],
        "before_after_pairs": [
            {
                "room_type": pair["room_type"],
                "before": enrich_photo_urls(pair["before"]) if pair.get("before") else None,
                "after": enrich_photo_urls(pair["after"]) if pair.get("after") else None,
            }
            for pair in pairs
        ],
    }
