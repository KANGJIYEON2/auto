"""
파일 버전 지옥 해결 도구

공유 드라이브에서 "최종_진짜최종_v3" 같은 중복 파일을 정리합니다.

사용법:
  python version_resolver.py scan C:/공유폴더                    # 유사 파일 스캔
  python version_resolver.py scan C:/공유폴더 --threshold 0.6    # 유사도 기준 조정
  python version_resolver.py scan C:/공유폴더 --archive          # 구버전 자동 정리
  python version_resolver.py report C:/공유폴더 -o report.html   # HTML 리포트 생성
"""

import os
import sys
import json
import shutil
import argparse
import hashlib
from datetime import datetime
from pathlib import Path
from difflib import SequenceMatcher
from collections import defaultdict

try:
    from openpyxl import load_workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


# ── 파일 유사도 분석 ──────────────────────────────────

def normalize_filename(name: str) -> str:
    """파일명에서 버전/날짜 패턴 제거하여 원본 이름 추정"""
    import re
    stem = Path(name).stem
    # 흔한 버전 패턴 제거
    patterns = [
        r'_?v\d+',           # v1, v2, _v3
        r'_?\d{8}',          # 20240101
        r'_?\(\d+\)',        # (1), (2)
        r'_?최종',
        r'_?진짜',
        r'_?수정',
        r'_?완료',
        r'_?final',
        r'_?revised',
        r'_?edit',
        r'_?new',
        r'_?old',
        r'_?copy',
        r'_?사본',
        r'_?백업',
        r'\s+',              # 공백 정리
    ]
    cleaned = stem
    for p in patterns:
        cleaned = re.sub(p, '', cleaned, flags=re.IGNORECASE)
    return cleaned.strip('_- ').lower()


def filename_similarity(name1: str, name2: str) -> float:
    """두 파일명의 유사도 (0~1)"""
    norm1 = normalize_filename(name1)
    norm2 = normalize_filename(name2)

    if norm1 == norm2:
        return 1.0

    return SequenceMatcher(None, norm1, norm2).ratio()


def file_hash(filepath: Path) -> str:
    """파일 MD5 해시"""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def get_file_info(filepath: Path) -> dict:
    """파일 기본 정보"""
    stat = filepath.stat()
    return {
        "path": str(filepath),
        "name": filepath.name,
        "size": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        "modified_ts": stat.st_mtime,
        "ext": filepath.suffix.lower(),
        "hash": file_hash(filepath),
    }


# ── 그룹핑 ────────────────────────────────────────────

def group_similar_files(folder: str, threshold: float = 0.7, extensions: list = None) -> list:
    """유사 파일명끼리 그룹핑"""
    folder_path = Path(folder)

    if extensions is None:
        extensions = ['.xlsx', '.xls', '.docx', '.doc', '.pptx', '.ppt',
                      '.pdf', '.hwp', '.txt', '.csv']

    # 파일 수집
    files = []
    for f in folder_path.rglob("*"):
        if f.is_file() and f.suffix.lower() in extensions:
            files.append(f)

    if not files:
        print("해당 폴더에 분석할 파일이 없습니다.")
        return []

    print(f"스캔 대상: {len(files)}개 파일")

    # 유사도 기반 그룹핑
    groups = []
    assigned = set()

    for i, f1 in enumerate(files):
        if i in assigned:
            continue

        group = [f1]
        assigned.add(i)

        for j, f2 in enumerate(files):
            if j in assigned or j <= i:
                continue
            # 같은 확장자끼리만 비교
            if f1.suffix.lower() != f2.suffix.lower():
                continue
            sim = filename_similarity(f1.name, f2.name)
            if sim >= threshold:
                group.append(f2)
                assigned.add(j)

        if len(group) > 1:
            groups.append(group)

    return groups


# ── 그룹 분석 ─────────────────────────────────────────

def analyze_group(group: list) -> dict:
    """그룹 내 파일 분석: 최신본 식별"""
    file_infos = [get_file_info(f) for f in group]

    # 수정일 기준 정렬
    file_infos.sort(key=lambda x: x["modified_ts"], reverse=True)

    # 완전 동일 파일 찾기
    hash_groups = defaultdict(list)
    for info in file_infos:
        hash_groups[info["hash"]].append(info)

    duplicates = {h: files for h, files in hash_groups.items() if len(files) > 1}

    # 최신본
    latest = file_infos[0]

    # Word 내용 비교 (가능한 경우)
    content_diff = None
    if HAS_DOCX and all(f["ext"] in [".docx"] for f in file_infos):
        if len(file_infos) >= 2:
            content_diff = compare_docx(file_infos[0]["path"], file_infos[1]["path"])

    return {
        "files": file_infos,
        "latest": latest,
        "duplicates": duplicates,
        "content_diff": content_diff,
    }


def compare_docx(path1: str, path2: str) -> dict:
    """두 Word 문서의 내용 비교"""
    try:
        doc1 = Document(path1)
        doc2 = Document(path2)

        text1 = "\n".join(p.text for p in doc1.paragraphs)
        text2 = "\n".join(p.text for p in doc2.paragraphs)

        if text1 == text2:
            return {"identical": True, "message": "내용이 완전히 동일합니다."}

        matcher = SequenceMatcher(None, text1.splitlines(), text2.splitlines())
        ratio = matcher.ratio()

        changes = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != "equal":
                changes.append({
                    "type": tag,
                    "old": text1.splitlines()[i1:i2][:3],
                    "new": text2.splitlines()[j1:j2][:3],
                })

        return {
            "identical": False,
            "similarity": round(ratio * 100, 1),
            "changes_count": len(changes),
            "sample_changes": changes[:5],
        }
    except Exception as e:
        return {"error": str(e)}


# ── 리포트 생성 ───────────────────────────────────────

def generate_text_report(groups: list, analyses: list) -> str:
    """텍스트 리포트"""
    lines = []
    lines.append("=" * 60)
    lines.append("  파일 버전 분석 리포트")
    lines.append(f"  생성일: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 60)
    lines.append("")

    if not groups:
        lines.append("유사 파일 그룹이 없습니다. 깔끔한 폴더입니다!")
        return "\n".join(lines)

    lines.append(f"발견된 유사 파일 그룹: {len(groups)}개")
    lines.append("")

    for i, (group, analysis) in enumerate(zip(groups, analyses), 1):
        lines.append(f"─── 그룹 {i} ───")
        lines.append(f"  ★ 최신본: {analysis['latest']['name']}")
        lines.append(f"     수정일: {analysis['latest']['modified']}")
        lines.append(f"     크기: {format_size(analysis['latest']['size'])}")
        lines.append("")

        for fi in analysis["files"]:
            marker = " ★" if fi == analysis["latest"] else ""
            lines.append(f"  {'→' if fi == analysis['latest'] else ' '} {fi['name']}{marker}")
            lines.append(f"    수정일: {fi['modified']} | 크기: {format_size(fi['size'])}")

        if analysis["duplicates"]:
            lines.append(f"\n  ⚠ 완전 동일 파일 {len(analysis['duplicates'])}쌍 발견!")

        if analysis["content_diff"] and not analysis["content_diff"].get("error"):
            diff = analysis["content_diff"]
            if diff.get("identical"):
                lines.append("  ⚠ Word 내용이 완전히 동일합니다 (파일명만 다름)")
            else:
                lines.append(f"  내용 유사도: {diff.get('similarity', '?')}%")
                lines.append(f"  변경 구간: {diff.get('changes_count', '?')}곳")

        lines.append("")

    return "\n".join(lines)


def generate_html_report(groups: list, analyses: list) -> str:
    """HTML 리포트"""
    html = []
    html.append("<!DOCTYPE html><html><head><meta charset='utf-8'>")
    html.append("<title>파일 버전 분석 리포트</title>")
    html.append("<style>")
    html.append("body{font-family:'맑은 고딕',sans-serif;max-width:900px;margin:40px auto;padding:0 20px;background:#f5f5f5}")
    html.append(".group{background:white;border-radius:8px;padding:20px;margin:20px 0;box-shadow:0 2px 4px rgba(0,0,0,0.1)}")
    html.append(".latest{background:#e8f5e9;padding:8px 12px;border-radius:4px;border-left:4px solid #4caf50}")
    html.append(".file{padding:6px 12px;margin:4px 0;border-radius:4px;background:#fafafa}")
    html.append(".warn{color:#f57c00;font-weight:bold}")
    html.append("h1{color:#333}h2{color:#555;border-bottom:1px solid #ddd;padding-bottom:8px}")
    html.append("</style></head><body>")
    html.append(f"<h1>파일 버전 분석 리포트</h1>")
    html.append(f"<p>생성일: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 그룹: {len(groups)}개</p>")

    for i, (group, analysis) in enumerate(zip(groups, analyses), 1):
        html.append(f"<div class='group'>")
        html.append(f"<h2>그룹 {i}</h2>")
        html.append(f"<div class='latest'>★ 최신본: <strong>{analysis['latest']['name']}</strong>")
        html.append(f" ({analysis['latest']['modified']}, {format_size(analysis['latest']['size'])})</div>")

        for fi in analysis["files"]:
            cls = "latest" if fi == analysis["latest"] else "file"
            html.append(f"<div class='{cls}'>{fi['name']} — {fi['modified']} — {format_size(fi['size'])}</div>")

        if analysis["duplicates"]:
            html.append(f"<p class='warn'>⚠ 완전 동일 파일 {len(analysis['duplicates'])}쌍 발견</p>")

        html.append("</div>")

    html.append("</body></html>")
    return "\n".join(html)


def format_size(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}TB"


# ── 아카이브 ──────────────────────────────────────────

def archive_old_versions(groups: list, analyses: list):
    """구버전 파일을 _archive 폴더로 이동"""
    moved = 0

    for group, analysis in zip(groups, analyses):
        latest_path = analysis["latest"]["path"]

        for fi in analysis["files"]:
            if fi["path"] == latest_path:
                continue

            src = Path(fi["path"])
            archive_dir = src.parent / "_archive"
            archive_dir.mkdir(exist_ok=True)
            dest = archive_dir / src.name

            # 이미 존재하면 번호 붙이기
            counter = 1
            while dest.exists():
                dest = archive_dir / f"{src.stem}_{counter}{src.suffix}"
                counter += 1

            shutil.move(str(src), str(dest))
            print(f"  이동: {src.name} → _archive/")
            moved += 1

    print(f"\n총 {moved}개 파일을 _archive로 이동했습니다.")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="파일 버전 지옥 해결 도구",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    sub = parser.add_subparsers(dest="command")

    # scan
    scan = sub.add_parser("scan", help="유사 파일 스캔 및 분석")
    scan.add_argument("folder", help="스캔할 폴더 경로")
    scan.add_argument("--threshold", type=float, default=0.7, help="유사도 기준 (0~1, 기본 0.7)")
    scan.add_argument("--archive", action="store_true", help="구버전을 _archive 폴더로 이동")

    # report
    report = sub.add_parser("report", help="분석 리포트 생성")
    report.add_argument("folder", help="스캔할 폴더 경로")
    report.add_argument("-o", "--output", default="version_report.html", help="리포트 파일 경로")
    report.add_argument("--threshold", type=float, default=0.7, help="유사도 기준")

    args = parser.parse_args()

    if args.command == "scan":
        groups = group_similar_files(args.folder, args.threshold)

        if not groups:
            print("유사 파일 그룹이 없습니다.")
            return

        analyses = [analyze_group(g) for g in groups]
        print(generate_text_report(groups, analyses))

        if args.archive:
            print("\n구버전 파일을 _archive로 이동합니다...")
            archive_old_versions(groups, analyses)

    elif args.command == "report":
        groups = group_similar_files(args.folder, args.threshold)
        analyses = [analyze_group(g) for g in groups]

        output = Path(args.output)
        if output.suffix == ".html":
            content = generate_html_report(groups, analyses)
        else:
            content = generate_text_report(groups, analyses)

        with open(output, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"리포트 저장 → {output}")

        # HTML이면 브라우저에서 열기
        if output.suffix == ".html":
            os.startfile(str(output))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
