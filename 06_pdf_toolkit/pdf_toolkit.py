"""
PDF 일괄 처리 도구

PDF 합치기/분리/워터마크/페이지 추출을 CLI로 처리합니다.

사용법:
  python pdf_toolkit.py merge file1.pdf file2.pdf -o merged.pdf
  python pdf_toolkit.py split input.pdf --pages 1-3,5,7-10
  python pdf_toolkit.py watermark input.pdf --text "대외비"
  python pdf_toolkit.py extract input.pdf --pages 3,5,7
  python pdf_toolkit.py info input.pdf
  python pdf_toolkit.py batch watermark ./pdfs --text "대외비"
"""

import sys
import argparse
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter, PdfMerger
except ImportError:
    try:
        from PyPDF2 import PdfReader, PdfWriter, PdfMerger
    except ImportError:
        print("[오류] pypdf 또는 PyPDF2가 필요합니다: pip install pypdf")
        sys.exit(1)

try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


# ── 유틸 ──────────────────────────────────────────────

def parse_page_ranges(page_str: str, max_pages: int) -> list:
    """페이지 범위 파싱: '1-3,5,7-10' → [0, 1, 2, 4, 6, 7, 8, 9]"""
    pages = set()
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


def format_size(size: int) -> str:
    for unit in ["B", "KB", "MB"]:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}GB"


# ── 합치기 ────────────────────────────────────────────

def merge_pdfs(files: list, output: str):
    """여러 PDF를 하나로 합치기"""
    merger = PdfMerger()

    for f in files:
        if not Path(f).exists():
            print(f"  [경고] 파일 없음: {f}")
            continue
        merger.append(f)
        reader = PdfReader(f)
        print(f"  + {Path(f).name} ({len(reader.pages)}페이지)")

    merger.write(output)
    merger.close()

    result = PdfReader(output)
    print(f"\n합치기 완료 → {output} (총 {len(result.pages)}페이지)")


# ── 분리 ──────────────────────────────────────────────

def split_pdf(input_file: str, pages: str = None, output_dir: str = None):
    """PDF 분리 (페이지별 또는 범위별)"""
    reader = PdfReader(input_file)
    total = len(reader.pages)
    stem = Path(input_file).stem

    if output_dir is None:
        output_dir = Path(input_file).parent / f"{stem}_분리"
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    if pages:
        # 범위로 분리
        page_indices = parse_page_ranges(pages, total)
        writer = PdfWriter()
        for i in page_indices:
            writer.add_page(reader.pages[i])

        out = Path(output_dir) / f"{stem}_p{pages.replace(',', '_')}.pdf"
        with open(out, "wb") as f:
            writer.write(f)
        print(f"  추출 완료: {out.name} ({len(page_indices)}페이지)")

    else:
        # 페이지별 분리
        for i in range(total):
            writer = PdfWriter()
            writer.add_page(reader.pages[i])

            out = Path(output_dir) / f"{stem}_p{i+1:03d}.pdf"
            with open(out, "wb") as f:
                writer.write(f)

        print(f"분리 완료: {total}개 파일 → {output_dir}")


# ── 워터마크 ──────────────────────────────────────────

def add_watermark(input_file: str, text: str, output: str = None, opacity: float = 0.15):
    """텍스트 워터마크 추가 (대각선, 반투명)"""
    if not HAS_REPORTLAB:
        print("[오류] reportlab이 필요합니다: pip install reportlab")
        return

    import io

    reader = PdfReader(input_file)

    if output is None:
        stem = Path(input_file).stem
        output = str(Path(input_file).parent / f"{stem}_워터마크.pdf")

    # 워터마크 PDF 생성
    first_page = reader.pages[0]
    width = float(first_page.mediabox.width)
    height = float(first_page.mediabox.height)

    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=(width, height))

    # 폰트 설정
    try:
        pdfmetrics.registerFont(TTFont("malgun", "malgun.ttf"))
        font_name = "malgun"
    except Exception:
        font_name = "Helvetica"

    c.setFont(font_name, 60)
    c.setFillAlpha(opacity)
    c.setFillColorRGB(0.5, 0.5, 0.5)

    # 대각선 워터마크
    c.saveState()
    c.translate(width / 2, height / 2)
    c.rotate(45)
    c.drawCentredString(0, 0, text)
    c.restoreState()

    c.save()
    packet.seek(0)
    watermark_reader = PdfReader(packet)
    watermark_page = watermark_reader.pages[0]

    # 각 페이지에 워터마크 적용
    writer = PdfWriter()
    for page in reader.pages:
        page.merge_page(watermark_page)
        writer.add_page(page)

    with open(output, "wb") as f:
        writer.write(f)

    print(f"워터마크 추가 완료 → {output} ({len(reader.pages)}페이지)")


# ── 페이지 추출 ───────────────────────────────────────

def extract_pages(input_file: str, pages: str, output: str = None):
    """특정 페이지만 추출"""
    reader = PdfReader(input_file)
    total = len(reader.pages)
    page_indices = parse_page_ranges(pages, total)

    if output is None:
        stem = Path(input_file).stem
        output = str(Path(input_file).parent / f"{stem}_추출.pdf")

    writer = PdfWriter()
    for i in page_indices:
        writer.add_page(reader.pages[i])

    with open(output, "wb") as f:
        writer.write(f)

    print(f"추출 완료 → {output} ({len(page_indices)}페이지)")


# ── 정보 조회 ─────────────────────────────────────────

def pdf_info(input_file: str):
    """PDF 기본 정보"""
    path = Path(input_file)
    reader = PdfReader(input_file)
    meta = reader.metadata

    print(f"파일: {path.name}")
    print(f"크기: {format_size(path.stat().st_size)}")
    print(f"페이지 수: {len(reader.pages)}")

    if meta:
        if meta.title:
            print(f"제목: {meta.title}")
        if meta.author:
            print(f"작성자: {meta.author}")
        if meta.creator:
            print(f"생성기: {meta.creator}")
        if meta.creation_date:
            print(f"생성일: {meta.creation_date}")

    # 페이지 크기
    first = reader.pages[0]
    w = float(first.mediabox.width)
    h = float(first.mediabox.height)
    print(f"페이지 크기: {w:.0f} x {h:.0f} pt ({w/72:.1f} x {h/72:.1f} inch)")


# ── 일괄 처리 ─────────────────────────────────────────

def batch_process(action: str, folder: str, **kwargs):
    """폴더 내 모든 PDF에 같은 작업 적용"""
    pdf_files = sorted(Path(folder).glob("*.pdf"))

    if not pdf_files:
        print("해당 폴더에 PDF 파일이 없습니다.")
        return

    print(f"대상: {len(pdf_files)}개 PDF 파일")
    print()

    for pdf in pdf_files:
        print(f"─── {pdf.name} ───")
        if action == "watermark":
            add_watermark(str(pdf), kwargs.get("text", "CONFIDENTIAL"))
        elif action == "info":
            pdf_info(str(pdf))
        elif action == "split":
            split_pdf(str(pdf), kwargs.get("pages"))
        print()


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PDF 일괄 처리 도구",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    # merge
    m = sub.add_parser("merge", help="PDF 합치기")
    m.add_argument("files", nargs="+", help="합칠 PDF 파일들")
    m.add_argument("-o", "--output", default="merged.pdf", help="출력 파일")

    # split
    s = sub.add_parser("split", help="PDF 분리")
    s.add_argument("file", help="분리할 PDF")
    s.add_argument("--pages", help="페이지 범위 (예: 1-3,5)")
    s.add_argument("-o", "--output-dir", help="출력 디렉토리")

    # watermark
    w = sub.add_parser("watermark", help="워터마크 추가")
    w.add_argument("file", help="대상 PDF")
    w.add_argument("--text", default="대외비", help="워터마크 텍스트")
    w.add_argument("--opacity", type=float, default=0.15, help="투명도 (0~1)")
    w.add_argument("-o", "--output", help="출력 파일")

    # extract
    e = sub.add_parser("extract", help="페이지 추출")
    e.add_argument("file", help="대상 PDF")
    e.add_argument("--pages", required=True, help="추출할 페이지 (예: 1,3,5-7)")
    e.add_argument("-o", "--output", help="출력 파일")

    # info
    i = sub.add_parser("info", help="PDF 정보 조회")
    i.add_argument("file", help="대상 PDF")

    # batch
    b = sub.add_parser("batch", help="일괄 처리")
    b.add_argument("action", choices=["watermark", "info", "split"], help="적용할 작업")
    b.add_argument("folder", help="PDF 폴더 경로")
    b.add_argument("--text", default="대외비", help="워터마크 텍스트")
    b.add_argument("--pages", help="페이지 범위")

    args = parser.parse_args()

    if args.command == "merge":
        merge_pdfs(args.files, args.output)
    elif args.command == "split":
        split_pdf(args.file, args.pages, args.output_dir)
    elif args.command == "watermark":
        add_watermark(args.file, args.text, args.output, args.opacity)
    elif args.command == "extract":
        extract_pages(args.file, args.pages, args.output)
    elif args.command == "info":
        pdf_info(args.file)
    elif args.command == "batch":
        batch_process(args.action, args.folder, text=args.text, pages=args.pages)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
