"""
PDF 서비스 FastAPI 라우터

각 엔드포인트에서 인증을 확인하고, 서비스 계층을 호출합니다.
prefix는 main.py에서 설정합니다.
"""

import sys
from pathlib import Path

# 백엔드 공용 인증 의존성 임포트
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.dependencies import get_current_user

from fastapi import APIRouter, Depends, HTTPException

from .schemas import (
    PdfMergeRequest,
    PdfSplitRequest,
    PdfWatermarkRequest,
    PdfExtractRequest,
    PdfInfoRequest,
    PdfInfoResponse,
    PdfResultResponse,
)
from . import service

router = APIRouter(tags=["PDF 도구"])


# ── 합치기 ────────────────────────────────────────────────

@router.post("/merge", response_model=PdfResultResponse, summary="PDF 합치기")
async def merge_pdfs(req: PdfMergeRequest, user=Depends(get_current_user)):
    """여러 PDF 파일을 하나로 합칩니다."""
    try:
        result = service.merge(
            s3_keys=req.s3_keys,
            output_name=req.output_name,
            user_id=user.id,
        )
        return PdfResultResponse(**result)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF 합치기 실패: {e}")


# ── 분리 ──────────────────────────────────────────────────

@router.post("/split", response_model=PdfResultResponse, summary="PDF 분리")
async def split_pdf(req: PdfSplitRequest, user=Depends(get_current_user)):
    """PDF를 페이지별 또는 범위별로 분리합니다."""
    try:
        result = service.split(
            s3_key=req.s3_key,
            pages=req.pages,
            user_id=user.id,
        )
        return PdfResultResponse(**result)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF 분리 실패: {e}")


# ── 워터마크 ──────────────────────────────────────────────

@router.post("/watermark", response_model=PdfResultResponse, summary="워터마크 추가")
async def add_watermark(req: PdfWatermarkRequest, user=Depends(get_current_user)):
    """PDF에 텍스트 워터마크를 추가합니다."""
    try:
        result = service.watermark(
            s3_key=req.s3_key,
            text=req.text,
            opacity=req.opacity,
            user_id=user.id,
        )
        return PdfResultResponse(**result)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"워터마크 추가 실패: {e}")


# ── 페이지 추출 ───────────────────────────────────────────

@router.post("/extract", response_model=PdfResultResponse, summary="페이지 추출")
async def extract_pages(req: PdfExtractRequest, user=Depends(get_current_user)):
    """PDF에서 특정 페이지만 추출합니다."""
    try:
        result = service.extract(
            s3_key=req.s3_key,
            pages=req.pages,
            user_id=user.id,
        )
        return PdfResultResponse(**result)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"페이지 추출 실패: {e}")


# ── 정보 조회 ─────────────────────────────────────────────

@router.post("/info", response_model=PdfInfoResponse, summary="PDF 정보 조회")
async def get_pdf_info(req: PdfInfoRequest, user=Depends(get_current_user)):
    """PDF 파일의 메타데이터를 조회합니다."""
    try:
        result = service.info(s3_key=req.s3_key)
        return PdfInfoResponse(**result)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF 정보 조회 실패: {e}")
