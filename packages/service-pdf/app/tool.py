"""
PDF 핵심 처리 함수

기존 pdf_toolkit.py의 CLI 로직을 서버에서 사용할 수 있도록 재구성.
pypdf와 reportlab을 사용하여 PDF 합치기/분리/워터마크/추출/정보조회를 수행합니다.
"""

import io
from pathlib import Path

from pypdf import PdfReader, PdfWriter, PdfMerger
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# ── 유틸 ──────────────────────────────────────────────────

def parse_page_ranges(page_str: str, max_pages: int) -> list[int]:
    """페이지 범위 문자열을 0-based 인덱스 리스트로 변환

    예: '1-3,5,7-10' → [0, 1, 2, 4, 6, 7, 8, 9]
    """
    pages: set[int] = set()
    for part in page_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            start = max(1, int(start))
            end = min(max_pages, int(end))
            pages.update(range(start - 1, end))
        else:
            p = int(part)
            if 1 <= p <= max_pages:
                pages.add(p - 1)
    return sorted(pages)


def _format_size(size: int) -> str:
    """파일 크기를 사람이 읽기 쉬운 형태로 변환"""
    for unit in ["B", "KB", "MB"]:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}GB"


# ── 합치기 ────────────────────────────────────────────────

def merge_pdfs(files: list[Path], output: Path) -> int:
    """여러 PDF를 하나로 합침

    Args:
        files: 합칠 PDF 파일 경로 목록
        output: 결과 파일 경로

    Returns:
        합쳐진 PDF의 총 페이지 수
    """
    merger = PdfMerger()

    for f in files:
        if not f.exists():
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {f}")
        merger.append(str(f))

    merger.write(str(output))
    merger.close()

    # 결과 페이지 수 반환
    result = PdfReader(str(output))
    return len(result.pages)


# ── 분리 ──────────────────────────────────────────────────

def split_pdf(input_file: Path, pages: str | None, output_dir: Path) -> list[Path]:
    """PDF를 분리하여 여러 파일로 저장

    Args:
        input_file: 원본 PDF 경로
        pages: 페이지 범위 (None이면 페이지별 분리)
        output_dir: 결과 파일 저장 디렉토리

    Returns:
        생성된 파일 경로 목록
    """
    reader = PdfReader(str(input_file))
    total = len(reader.pages)
    stem = input_file.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    result_files: list[Path] = []

    if pages:
        # 지정된 범위로 추출하여 단일 파일 생성
        page_indices = parse_page_ranges(pages, total)
        writer = PdfWriter()
        for i in page_indices:
            writer.add_page(reader.pages[i])

        out = output_dir / f"{stem}_p{pages.replace(',', '_')}.pdf"
        with open(out, "wb") as f:
            writer.write(f)
        result_files.append(out)
    else:
        # 페이지별 개별 파일로 분리
        for i in range(total):
            writer = PdfWriter()
            writer.add_page(reader.pages[i])

            out = output_dir / f"{stem}_p{i + 1:03d}.pdf"
            with open(out, "wb") as f:
                writer.write(f)
            result_files.append(out)

    return result_files


# ── 워터마크 ──────────────────────────────────────────────

def add_watermark(input_file: Path, text: str, output: Path, opacity: float = 0.15):
    """PDF에 대각선 텍스트 워터마크 추가

    Args:
        input_file: 원본 PDF 경로
        text: 워터마크 텍스트
        output: 결과 파일 경로
        opacity: 투명도 (0.0 ~ 1.0)
    """
    reader = PdfReader(str(input_file))

    # 첫 페이지 크기 기준으로 워터마크 생성
    first_page = reader.pages[0]
    width = float(first_page.mediabox.width)
    height = float(first_page.mediabox.height)

    # 워터마크 PDF를 메모리에 생성
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=(width, height))

    # 한글 폰트 설정 (없으면 기본 폰트 사용)
    try:
        pdfmetrics.registerFont(TTFont("malgun", "malgun.ttf"))
        font_name = "malgun"
    except Exception:
        font_name = "Helvetica"

    c.setFont(font_name, 60)
    c.setFillAlpha(opacity)
    c.setFillColorRGB(0.5, 0.5, 0.5)

    # 대각선 워터마크 배치
    c.saveState()
    c.translate(width / 2, height / 2)
    c.rotate(45)
    c.drawCentredString(0, 0, text)
    c.restoreState()

    c.save()
    packet.seek(0)

    watermark_reader = PdfReader(packet)
    watermark_page = watermark_reader.pages[0]

    # 모든 페이지에 워터마크 오버레이
    writer = PdfWriter()
    for page in reader.pages:
        page.merge_page(watermark_page)
        writer.add_page(page)

    with open(output, "wb") as f:
        writer.write(f)


# ── 페이지 추출 ───────────────────────────────────────────

def extract_pages(input_file: Path, pages: str, output: Path) -> int:
    """특정 페이지만 추출하여 새 PDF 생성

    Args:
        input_file: 원본 PDF 경로
        pages: 추출할 페이지 범위 (예: '1,3,5-7')
        output: 결과 파일 경로

    Returns:
        추출된 페이지 수
    """
    reader = PdfReader(str(input_file))
    total = len(reader.pages)
    page_indices = parse_page_ranges(pages, total)

    writer = PdfWriter()
    for i in page_indices:
        writer.add_page(reader.pages[i])

    with open(output, "wb") as f:
        writer.write(f)

    return len(page_indices)


# ── 정보 조회 ─────────────────────────────────────────────

def pdf_info(input_file: Path) -> dict:
    """PDF 메타데이터 및 기본 정보 조회

    Args:
        input_file: PDF 파일 경로

    Returns:
        filename, page_count, file_size, title, author, creator 포함 딕셔너리
    """
    path = Path(input_file)
    reader = PdfReader(str(input_file))
    meta = reader.metadata

    return {
        "filename": path.name,
        "page_count": len(reader.pages),
        "file_size": _format_size(path.stat().st_size),
        "title": meta.title if meta else None,
        "author": meta.author if meta else None,
        "creator": meta.creator if meta else None,
    }
