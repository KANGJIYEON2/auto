"""
회의 시간 빈틈 자동 탐색 도구

여러 참석자의 일정에서 공통 빈 시간을 자동으로 찾아줍니다.

사용법:
  python meeting_finder.py find 일정.csv --duration 60           # CSV에서 1시간 빈틈 찾기
  python meeting_finder.py find 일정.xlsx --duration 30          # 30분 빈틈 찾기
  python meeting_finder.py interactive                           # 대화형 모드
  python meeting_finder.py sample                                # 샘플 일정 파일 생성
"""

import sys
import json
import argparse
from datetime import datetime, timedelta, time as dt_time
from pathlib import Path
from collections import defaultdict

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


# ── 설정 ──────────────────────────────────────────────

WORK_START = dt_time(9, 0)    # 근무 시작
WORK_END = dt_time(18, 0)     # 근무 종료
LUNCH_START = dt_time(12, 0)  # 점심 시작
LUNCH_END = dt_time(13, 0)    # 점심 종료
SLOT_MINUTES = 15             # 탐색 슬롯 단위 (15분)


# ── 일정 로드 ─────────────────────────────────────────

def load_schedules_from_file(filepath: str) -> dict:
    """
    CSV/Excel에서 일정 로드
    형식: 이름, 날짜, 시작시간, 종료시간, 제목(선택)
    """
    path = Path(filepath)

    if not HAS_PANDAS:
        print("[오류] pandas가 필요합니다: pip install pandas openpyxl")
        return {}

    if path.suffix in [".xlsx", ".xls"]:
        df = pd.read_excel(filepath, dtype=str)
    else:
        for enc in ["utf-8", "cp949", "euc-kr"]:
            try:
                df = pd.read_csv(filepath, encoding=enc, dtype=str)
                break
            except UnicodeDecodeError:
                continue

    # 컬럼명 정규화
    col_map = {}
    for col in df.columns:
        c = str(col).strip().lower()
        if c in ["이름", "name", "참석자", "사람"]:
            col_map["name"] = col
        elif c in ["날짜", "date"]:
            col_map["date"] = col
        elif c in ["시작", "시작시간", "start", "from"]:
            col_map["start"] = col
        elif c in ["종료", "종료시간", "end", "to"]:
            col_map["end"] = col

    required = ["name", "date", "start", "end"]
    for r in required:
        if r not in col_map:
            print(f"[오류] '{r}' 컬럼을 찾을 수 없습니다.")
            print(f"  필요한 컬럼: 이름, 날짜, 시작시간, 종료시간")
            print(f"  발견된 컬럼: {list(df.columns)}")
            return {}

    # 사람별 바쁜 시간 정리
    schedules = defaultdict(list)

    for _, row in df.iterrows():
        name = str(row[col_map["name"]]).strip()
        date_str = str(row[col_map["date"]]).strip()
        start_str = str(row[col_map["start"]]).strip()
        end_str = str(row[col_map["end"]]).strip()

        try:
            date = parse_date_flex(date_str)
            start = parse_time_flex(start_str)
            end = parse_time_flex(end_str)

            schedules[name].append({
                "date": date,
                "start": start,
                "end": end,
            })
        except (ValueError, TypeError) as e:
            continue

    print(f"일정 로드: {len(schedules)}명")
    for name, events in schedules.items():
        print(f"  {name}: {len(events)}건")

    return dict(schedules)


def parse_date_flex(s: str) -> str:
    """유연한 날짜 파싱 → YYYY-MM-DD"""
    for fmt in ["%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d", "%m/%d", "%m.%d"]:
        try:
            d = datetime.strptime(s[:10], fmt)
            if d.year == 1900:  # 연도 없으면 올해
                d = d.replace(year=datetime.now().year)
            return d.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s


def parse_time_flex(s: str) -> str:
    """유연한 시간 파싱 → HH:MM"""
    s = s.strip().replace("시", ":").replace("분", "")
    for fmt in ["%H:%M", "%H:%M:%S", "%H%M"]:
        try:
            return datetime.strptime(s, fmt).strftime("%H:%M")
        except ValueError:
            continue
    return s


# ── 빈 시간 탐색 ─────────────────────────────────────

def find_available_slots(schedules: dict, duration_min: int = 60,
                         date_range: tuple = None) -> dict:
    """공통 빈 시간 탐색"""

    # 탐색 날짜 범위
    all_dates = set()
    for events in schedules.values():
        for e in events:
            all_dates.add(e["date"])

    if date_range:
        start_date = datetime.strptime(date_range[0], "%Y-%m-%d")
        end_date = datetime.strptime(date_range[1], "%Y-%m-%d")
        dates = []
        current = start_date
        while current <= end_date:
            if current.weekday() < 5:  # 평일만
                dates.append(current.strftime("%Y-%m-%d"))
            current += timedelta(days=1)
    else:
        dates = sorted(all_dates)

    if not dates:
        # 이번 주 평일
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        dates = [(monday + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(5)]

    people = list(schedules.keys())
    results = {}

    for date in dates:
        slots = generate_time_slots(date, duration_min)
        available = []

        for slot_start, slot_end in slots:
            is_free = True

            for person in people:
                person_events = [e for e in schedules[person] if e["date"] == date]

                for event in person_events:
                    event_start = event["start"]
                    event_end = event["end"]

                    # 시간 겹침 확인
                    if slot_start < event_end and slot_end > event_start:
                        is_free = False
                        break

                if not is_free:
                    break

            if is_free:
                available.append((slot_start, slot_end))

        # 연속 슬롯 합치기
        merged = merge_continuous_slots(available)

        if merged:
            results[date] = merged

    return results


def generate_time_slots(date: str, duration_min: int) -> list:
    """근무 시간 내 슬롯 생성 (점심시간 제외)"""
    slots = []

    current = datetime.strptime(f"{date} {WORK_START.strftime('%H:%M')}", "%Y-%m-%d %H:%M")
    end = datetime.strptime(f"{date} {WORK_END.strftime('%H:%M')}", "%Y-%m-%d %H:%M")
    lunch_s = datetime.strptime(f"{date} {LUNCH_START.strftime('%H:%M')}", "%Y-%m-%d %H:%M")
    lunch_e = datetime.strptime(f"{date} {LUNCH_END.strftime('%H:%M')}", "%Y-%m-%d %H:%M")

    while current + timedelta(minutes=duration_min) <= end:
        slot_end = current + timedelta(minutes=duration_min)

        # 점심시간 제외
        if not (current < lunch_e and slot_end > lunch_s):
            slots.append((current.strftime("%H:%M"), slot_end.strftime("%H:%M")))

        current += timedelta(minutes=SLOT_MINUTES)

    return slots


def merge_continuous_slots(slots: list) -> list:
    """연속 슬롯 합치기"""
    if not slots:
        return []

    merged = [list(slots[0])]

    for start, end in slots[1:]:
        if start == merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])

    return [tuple(s) for s in merged]


# ── 결과 출력 ─────────────────────────────────────────

def print_results(results: dict, people: list, duration_min: int):
    """결과를 보기 좋게 출력"""
    weekday_names = ["월", "화", "수", "목", "금", "토", "일"]

    print()
    print("=" * 55)
    print(f"  공통 빈 시간 탐색 결과")
    print(f"  참석자: {', '.join(people)}")
    print(f"  회의 시간: {duration_min}분")
    print("=" * 55)

    if not results:
        print("\n  가능한 시간이 없습니다.")
        return

    for date, slots in sorted(results.items()):
        dt = datetime.strptime(date, "%Y-%m-%d")
        wd = weekday_names[dt.weekday()]
        print(f"\n  {date} ({wd})")

        for start, end in slots:
            # 시간 길이 계산
            s = datetime.strptime(start, "%H:%M")
            e = datetime.strptime(end, "%H:%M")
            mins = int((e - s).total_seconds() / 60)
            bar = "█" * (mins // 15)
            print(f"    {start} ~ {end}  ({mins}분) {bar}")

    # 복붙용 텍스트
    print("\n" + "─" * 55)
    print("  [복사용 텍스트]")
    print()
    text = format_for_messenger(results, people, duration_min)
    print(text)


def format_for_messenger(results: dict, people: list, duration_min: int) -> str:
    """메신저 복붙용 텍스트"""
    weekday_names = ["월", "화", "수", "목", "금", "토", "일"]
    lines = []
    lines.append(f"회의 가능 시간 ({duration_min}분)")
    lines.append(f"참석자: {', '.join(people)}")
    lines.append("")

    for date, slots in sorted(results.items()):
        dt = datetime.strptime(date, "%Y-%m-%d")
        wd = weekday_names[dt.weekday()]
        slot_strs = [f"{s}~{e}" for s, e in slots]
        lines.append(f"{date}({wd}): {' / '.join(slot_strs)}")

    return "\n".join(lines)


# ── 대화형 모드 ───────────────────────────────────────

def interactive_mode():
    """대화형으로 일정 입력 및 탐색"""
    print("=" * 50)
    print("  회의 시간 찾기 (대화형)")
    print("=" * 50)
    print()

    schedules = defaultdict(list)

    # 참석자 입력
    people_str = input("참석자 이름 (쉼표 구분): ").strip()
    people = [p.strip() for p in people_str.split(",")]

    # 날짜 범위
    date_input = input("탐색 날짜 (예: 2024-05-20, 빈칸=이번 주): ").strip()
    if date_input:
        dates = [d.strip() for d in date_input.split(",")]
    else:
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        dates = [(monday + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(5)]

    # 회의 시간
    duration = int(input("회의 시간(분, 기본 60): ").strip() or "60")

    # 각 사람별 바쁜 시간 입력
    print()
    for person in people:
        print(f"\n--- {person}의 바쁜 시간 (빈 줄로 종료) ---")
        print("  형식: 날짜 시작 종료 (예: 2024-05-20 10:00 11:30)")
        print("  또는: 시작 종료 (예: 10:00 11:30 → 모든 날짜에 적용)")

        while True:
            line = input("  > ").strip()
            if not line:
                break

            parts = line.split()
            if len(parts) == 3:
                d, s, e = parts
                schedules[person].append({
                    "date": parse_date_flex(d),
                    "start": parse_time_flex(s),
                    "end": parse_time_flex(e),
                })
            elif len(parts) == 2:
                s, e = parts
                for d in dates:
                    schedules[person].append({
                        "date": d,
                        "start": parse_time_flex(s),
                        "end": parse_time_flex(e),
                    })

    # 탐색
    results = find_available_slots(dict(schedules), duration)
    print_results(results, people, duration)


# ── 샘플 ──────────────────────────────────────────────

def create_sample():
    """샘플 일정 CSV 생성"""
    today = datetime.now()
    monday = today - timedelta(days=today.weekday())
    dates = [(monday + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(5)]

    lines = ["이름,날짜,시작시간,종료시간,제목"]
    sample_data = [
        ("김철수", 0, "09:00", "10:00", "주간회의"),
        ("김철수", 0, "14:00", "15:00", "고객미팅"),
        ("김철수", 2, "10:00", "11:30", "프로젝트 리뷰"),
        ("이영희", 0, "10:00", "11:00", "팀미팅"),
        ("이영희", 1, "09:00", "10:30", "교육"),
        ("이영희", 3, "14:00", "16:00", "워크숍"),
        ("박지민", 0, "09:00", "09:30", "조회"),
        ("박지민", 1, "13:00", "14:00", "점심미팅"),
        ("박지민", 2, "15:00", "17:00", "세미나"),
        ("박지민", 4, "09:00", "12:00", "외근"),
    ]

    for name, day_idx, start, end, title in sample_data:
        lines.append(f"{name},{dates[day_idx]},{start},{end},{title}")

    output = Path(__file__).parent / "sample_schedule.csv"
    output.write_text("\n".join(lines), encoding="utf-8-sig")
    print(f"샘플 일정 생성 → {output}")
    print(f"날짜 범위: {dates[0]} ~ {dates[4]}")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="회의 시간 빈틈 자동 탐색")
    sub = parser.add_subparsers(dest="command")

    # find
    f = sub.add_parser("find", help="빈 시간 탐색")
    f.add_argument("file", help="일정 파일 (CSV/Excel)")
    f.add_argument("--duration", "-d", type=int, default=60, help="회의 시간(분)")
    f.add_argument("--start-date", help="탐색 시작일")
    f.add_argument("--end-date", help="탐색 종료일")

    # interactive
    sub.add_parser("interactive", help="대화형 모드")

    # sample
    sub.add_parser("sample", help="샘플 일정 생성")

    args = parser.parse_args()

    if args.command == "find":
        schedules = load_schedules_from_file(args.file)
        if not schedules:
            return
        date_range = None
        if args.start_date and args.end_date:
            date_range = (args.start_date, args.end_date)
        results = find_available_slots(schedules, args.duration, date_range)
        print_results(results, list(schedules.keys()), args.duration)

    elif args.command == "interactive":
        interactive_mode()

    elif args.command == "sample":
        create_sample()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
