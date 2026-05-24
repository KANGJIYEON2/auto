"""
법인카드 내역 ↔ 영수증 자동 매칭 도구

카드 사용 내역(CSV/Excel)과 영수증 이미지/PDF를 자동 매칭합니다.

사용법:
  python receipt_matcher.py match 카드내역.xlsx ./영수증폴더
  python receipt_matcher.py match 카드내역.csv ./영수증폴더 -o 정산보고서.xlsx
  python receipt_matcher.py scan ./영수증폴더                    # 영수증 OCR 미리보기
  python receipt_matcher.py report 카드내역.xlsx ./영수증폴더    # 매칭 리포트 생성
  python receipt_matcher.py rename ./영수증폴더 카드내역.xlsx    # 영수증 파일명 자동 변경
"""

import os
import re
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    print("[경고] pandas 없음. pip install pandas openpyxl")

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import pytesseract
    HAS_OCR = True
except ImportError:
    HAS_OCR = False


# ── 카드 내역 파싱 ────────────────────────────────────

def load_card_statement(filepath: str) -> list:
    """카드 내역 파일 로드 → 표준 형식 리스트"""
    path = Path(filepath)

    if not HAS_PANDAS:
        print("[오류] pandas가 필요합니다: pip install pandas openpyxl")
        return []

    if path.suffix in [".xlsx", ".xls"]:
        df = pd.read_excel(filepath)
    elif path.suffix == ".csv":
        # 인코딩 자동 감지
        for enc in ["utf-8", "cp949", "euc-kr"]:
            try:
                df = pd.read_csv(filepath, encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            print(f"[오류] 파일 인코딩을 감지할 수 없습니다: {filepath}")
            return []
    else:
        print(f"[오류] 지원하지 않는 형식: {path.suffix}")
        return []

    # 컬럼명 자동 매핑
    col_map = find_columns(df)
    if not col_map:
        print("[오류] 날짜/금액 컬럼을 찾을 수 없습니다.")
        print(f"  발견된 컬럼: {list(df.columns)}")
        return []

    records = []
    for _, row in df.iterrows():
        date_val = row[col_map["date"]]
        amount_val = row[col_map["amount"]]
        merchant = str(row[col_map["merchant"]]) if col_map.get("merchant") else ""

        # 날짜 파싱
        date_str = parse_date(date_val)
        # 금액 파싱
        amount = parse_amount(amount_val)

        if date_str and amount:
            records.append({
                "date": date_str,
                "amount": amount,
                "merchant": merchant.strip(),
                "raw": row.to_dict(),
            })

    print(f"카드 내역 로드: {len(records)}건")
    return records


def find_columns(df) -> dict:
    """컬럼명 자동 감지"""
    col_map = {}
    for col in df.columns:
        col_lower = str(col).lower()
        if any(k in col_lower for k in ["날짜", "일자", "date", "거래일", "사용일", "승인일"]):
            col_map["date"] = col
        elif any(k in col_lower for k in ["금액", "amount", "결제금액", "사용금액", "승인금액"]):
            col_map["amount"] = col
        elif any(k in col_lower for k in ["가맹점", "merchant", "상호", "사용처", "이용처"]):
            col_map["merchant"] = col

    return col_map if "date" in col_map and "amount" in col_map else {}


def parse_date(val) -> str:
    """다양한 날짜 형식 → YYYY-MM-DD"""
    if pd.isna(val):
        return None
    s = str(val).strip()

    for fmt in ["%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d", "%Y%m%d",
                "%m/%d/%Y", "%d-%m-%Y"]:
        try:
            return datetime.strptime(s[:10], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def parse_amount(val) -> int:
    """금액 파싱 (콤마, 원 기호 등 제거)"""
    if pd.isna(val):
        return None
    s = str(val).replace(",", "").replace("원", "").replace("₩", "").replace(" ", "")
    try:
        return abs(int(float(s)))
    except ValueError:
        return None


# ── 영수증 스캔 ───────────────────────────────────────

def scan_receipts(folder: str) -> list:
    """영수증 폴더 스캔 → 정보 추출"""
    folder_path = Path(folder)
    extensions = [".jpg", ".jpeg", ".png", ".bmp", ".pdf", ".tiff", ".tif"]
    files = [f for f in folder_path.iterdir() if f.suffix.lower() in extensions]

    if not files:
        print("영수증 파일이 없습니다.")
        return []

    receipts = []
    for f in sorted(files):
        info = {
            "path": str(f),
            "name": f.name,
            "size": f.stat().st_size,
            "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d"),
        }

        # 파일명에서 정보 추출 시도
        fname_info = extract_from_filename(f.name)
        info.update(fname_info)

        # OCR 시도
        if HAS_OCR and HAS_PIL and f.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]:
            ocr_info = extract_from_ocr(str(f))
            # OCR 결과가 있으면 우선
            if ocr_info.get("amount"):
                info["amount"] = ocr_info["amount"]
            if ocr_info.get("date"):
                info["date_ocr"] = ocr_info["date"]
            info["ocr_text"] = ocr_info.get("text", "")

        receipts.append(info)

    print(f"영수증 스캔: {len(receipts)}건")
    return receipts


def extract_from_filename(filename: str) -> dict:
    """파일명에서 금액, 날짜 추출"""
    info = {}
    stem = Path(filename).stem

    # 금액 패턴: 15000, 15,000, 15000원
    amount_match = re.search(r'(\d{1,3}(?:,\d{3})*|\d{4,})(?:원)?', stem)
    if amount_match:
        amt_str = amount_match.group(1).replace(",", "")
        try:
            info["amount_from_name"] = int(amt_str)
        except ValueError:
            pass

    # 날짜 패턴
    date_match = re.search(r'(\d{4}[-./]?\d{2}[-./]?\d{2})', stem)
    if date_match:
        info["date_from_name"] = parse_date(date_match.group(1))

    return info


def extract_from_ocr(image_path: str) -> dict:
    """OCR로 영수증에서 정보 추출"""
    info = {}
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang="kor+eng")
        info["text"] = text

        # 금액 추출 (가장 큰 숫자)
        amounts = re.findall(r'(\d{1,3}(?:,\d{3})+|\d{4,})', text)
        if amounts:
            parsed = [int(a.replace(",", "")) for a in amounts]
            info["amount"] = max(parsed)  # 가장 큰 금액 = 총액 추정

        # 날짜 추출
        date_match = re.search(r'(\d{4}[-./]\d{2}[-./]\d{2})', text)
        if date_match:
            info["date"] = parse_date(date_match.group(1))

    except Exception as e:
        info["error"] = str(e)

    return info


# ── 매칭 ──────────────────────────────────────────────

def match_records(card_records: list, receipts: list) -> dict:
    """카드 내역 ↔ 영수증 매칭"""
    matched = []
    unmatched_cards = []
    unmatched_receipts = list(range(len(receipts)))

    for card in card_records:
        best_match = None
        best_score = 0
        best_idx = None

        for ri in unmatched_receipts:
            receipt = receipts[ri]
            score = calculate_match_score(card, receipt)
            if score > best_score:
                best_score = score
                best_match = receipt
                best_idx = ri

        if best_score >= 50:  # 50점 이상이면 매칭
            matched.append({
                "card": card,
                "receipt": best_match,
                "score": best_score,
            })
            unmatched_receipts.remove(best_idx)
        else:
            unmatched_cards.append(card)

    return {
        "matched": matched,
        "unmatched_cards": unmatched_cards,
        "unmatched_receipts": [receipts[i] for i in unmatched_receipts],
    }


def calculate_match_score(card: dict, receipt: dict) -> int:
    """매칭 점수 계산 (0~100)"""
    score = 0
    card_amount = card["amount"]

    # 금액 비교 (가장 중요)
    receipt_amount = (receipt.get("amount")
                      or receipt.get("amount_from_name")
                      or 0)

    if receipt_amount and card_amount:
        if card_amount == receipt_amount:
            score += 60
        elif abs(card_amount - receipt_amount) <= card_amount * 0.05:
            score += 40  # 5% 이내 오차

    # 날짜 비교
    card_date = card.get("date")
    receipt_date = (receipt.get("date_ocr")
                    or receipt.get("date_from_name")
                    or receipt.get("modified"))

    if card_date and receipt_date:
        try:
            cd = datetime.strptime(card_date, "%Y-%m-%d")
            rd = datetime.strptime(receipt_date, "%Y-%m-%d")
            diff = abs((cd - rd).days)
            if diff == 0:
                score += 30
            elif diff <= 1:
                score += 20
            elif diff <= 3:
                score += 10
        except ValueError:
            pass

    # 가맹점명이 파일명에 포함
    merchant = card.get("merchant", "").lower()
    receipt_name = receipt.get("name", "").lower()
    if merchant and merchant in receipt_name:
        score += 10

    return min(score, 100)


# ── 리포트 생성 ───────────────────────────────────────

def generate_report(result: dict, output: str = None):
    """매칭 결과 리포트"""
    matched = result["matched"]
    unmatched_cards = result["unmatched_cards"]
    unmatched_receipts = result["unmatched_receipts"]

    print("\n" + "=" * 60)
    print("  매칭 결과 리포트")
    print("=" * 60)

    print(f"\n  매칭 성공: {len(matched)}건")
    print(f"  미매칭 카드내역: {len(unmatched_cards)}건")
    print(f"  미매칭 영수증: {len(unmatched_receipts)}건")

    if matched:
        print(f"\n─── 매칭 성공 ───")
        for m in matched:
            card = m["card"]
            receipt = m["receipt"]
            print(f"  {card['date']} | {card['amount']:>10,}원 | {card['merchant'][:15]:<15} ↔ {receipt['name']}")

    if unmatched_cards:
        print(f"\n─── 미매칭 카드내역 (영수증 없음) ───")
        for card in unmatched_cards:
            print(f"  {card['date']} | {card['amount']:>10,}원 | {card['merchant']}")

    if unmatched_receipts:
        print(f"\n─── 미매칭 영수증 (카드내역 없음) ───")
        for r in unmatched_receipts:
            amt = r.get("amount") or r.get("amount_from_name") or "?"
            print(f"  {r['name']} | {amt}")

    # 엑셀 리포트
    if output and HAS_OPENPYXL:
        save_excel_report(result, output)


def save_excel_report(result: dict, output: str):
    """정산 보고서 엑셀 생성"""
    wb = Workbook()

    # 매칭 결과 시트
    ws = wb.active
    ws.title = "매칭결과"

    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, name="맑은 고딕")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin")
    )

    headers = ["상태", "날짜", "금액", "가맹점", "영수증 파일", "매칭 점수"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="center")

    row = 2

    # 매칭 성공
    match_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    for m in result["matched"]:
        card = m["card"]
        ws.cell(row=row, column=1, value="매칭").fill = match_fill
        ws.cell(row=row, column=2, value=card["date"])
        ws.cell(row=row, column=3, value=card["amount"])
        ws.cell(row=row, column=4, value=card["merchant"])
        ws.cell(row=row, column=5, value=m["receipt"]["name"])
        ws.cell(row=row, column=6, value=f"{m['score']}점")
        for col in range(1, 7):
            ws.cell(row=row, column=col).border = thin_border
        row += 1

    # 미매칭 카드
    miss_fill = PatternFill(start_color="FCE4EC", end_color="FCE4EC", fill_type="solid")
    for card in result["unmatched_cards"]:
        ws.cell(row=row, column=1, value="영수증 없음").fill = miss_fill
        ws.cell(row=row, column=2, value=card["date"])
        ws.cell(row=row, column=3, value=card["amount"])
        ws.cell(row=row, column=4, value=card["merchant"])
        ws.cell(row=row, column=5, value="-")
        ws.cell(row=row, column=6, value="-")
        for col in range(1, 7):
            ws.cell(row=row, column=col).border = thin_border
        row += 1

    # 열 너비
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 30
    ws.column_dimensions["F"].width = 12

    wb.save(output)
    print(f"\n정산 보고서 저장 → {output}")


# ── 파일명 변경 ───────────────────────────────────────

def rename_receipts(folder: str, card_file: str):
    """매칭된 영수증 파일을 가맹점_금액_날짜 형식으로 리네임"""
    card_records = load_card_statement(card_file)
    receipts = scan_receipts(folder)
    result = match_records(card_records, receipts)

    renamed = 0
    for m in result["matched"]:
        card = m["card"]
        receipt = m["receipt"]
        old_path = Path(receipt["path"])

        merchant = card["merchant"][:10].replace("/", "_")
        new_name = f"{card['date']}_{merchant}_{card['amount']}원{old_path.suffix}"
        new_path = old_path.parent / new_name

        if new_path.exists():
            continue

        old_path.rename(new_path)
        print(f"  {old_path.name} → {new_name}")
        renamed += 1

    print(f"\n{renamed}개 파일 이름 변경 완료")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="법인카드 영수증 자동 매칭 도구")
    sub = parser.add_subparsers(dest="command")

    # match
    m = sub.add_parser("match", help="카드내역 ↔ 영수증 매칭")
    m.add_argument("card_file", help="카드 내역 파일 (CSV/Excel)")
    m.add_argument("receipt_folder", help="영수증 폴더")
    m.add_argument("-o", "--output", help="정산 보고서 출력 (Excel)")

    # scan
    s = sub.add_parser("scan", help="영수증 폴더 스캔")
    s.add_argument("folder", help="영수증 폴더")

    # report
    r = sub.add_parser("report", help="매칭 리포트 생성")
    r.add_argument("card_file", help="카드 내역 파일")
    r.add_argument("receipt_folder", help="영수증 폴더")
    r.add_argument("-o", "--output", default="정산보고서.xlsx", help="출력 파일")

    # rename
    rn = sub.add_parser("rename", help="영수증 파일명 자동 변경")
    rn.add_argument("folder", help="영수증 폴더")
    rn.add_argument("card_file", help="카드 내역 파일")

    args = parser.parse_args()

    if args.command == "match":
        cards = load_card_statement(args.card_file)
        receipts = scan_receipts(args.receipt_folder)
        result = match_records(cards, receipts)
        generate_report(result, args.output)

    elif args.command == "scan":
        receipts = scan_receipts(args.folder)
        for r in receipts:
            amt = r.get("amount") or r.get("amount_from_name") or "?"
            date = r.get("date_ocr") or r.get("date_from_name") or r.get("modified")
            print(f"  {r['name']:<30} | 금액: {amt} | 날짜: {date}")

    elif args.command == "report":
        cards = load_card_statement(args.card_file)
        receipts = scan_receipts(args.receipt_folder)
        result = match_records(cards, receipts)
        generate_report(result, args.output)

    elif args.command == "rename":
        rename_receipts(args.folder, args.card_file)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
