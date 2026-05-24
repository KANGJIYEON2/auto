"""
아침 출근 루틴 원클릭 세팅

출근 시 매일 같은 프로그램/웹사이트/폴더를 자동으로 열어줍니다.

사용법:
  python morning_routine.py                  # 기본 루틴 실행
  python morning_routine.py --preset 회의날   # 특정 프리셋 실행
  python morning_routine.py setup            # 대화형 초기 설정
  python morning_routine.py list             # 프리셋 목록 보기
  python morning_routine.py edit             # 설정 파일 열기
"""

import os
import sys
import json
import time
import subprocess
import webbrowser
import argparse
from pathlib import Path
from datetime import datetime


CONFIG_FILE = Path(__file__).parent / "routines.json"

SAMPLE_CONFIG = {
    "default_preset": "평일",
    "presets": {
        "평일": {
            "description": "일반 출근일 루틴",
            "programs": [
                {"path": "outlook", "delay": 2, "comment": "아웃룩 메일"},
                {"path": "ms-teams:", "delay": 1, "comment": "팀즈 (URI 스킴)"},
            ],
            "websites": [
                {"url": "https://mail.google.com", "delay": 0.5, "comment": "구글 메일"},
                {"url": "https://calendar.google.com", "delay": 0.5, "comment": "구글 캘린더"},
            ],
            "folders": [
                {"path": "%USERPROFILE%\\Desktop", "comment": "바탕화면"},
                {"path": "%USERPROFILE%\\Documents", "comment": "문서"},
            ],
        },
        "회의날": {
            "description": "회의 있는 날 루틴",
            "programs": [
                {"path": "outlook", "delay": 2},
                {"path": "ms-teams:", "delay": 1},
                {"path": "POWERPNT", "delay": 1, "comment": "파워포인트"},
            ],
            "websites": [
                {"url": "https://calendar.google.com", "delay": 0.5},
            ],
            "folders": [],
        },
    }
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def expand_path(path: str) -> str:
    """환경변수 확장"""
    return os.path.expandvars(path)


# ── 루틴 실행 ─────────────────────────────────────────

def run_routine(preset_name: str = None):
    cfg = load_config()
    if not cfg:
        print("설정 파일이 없습니다. 'setup' 명령으로 먼저 설정하세요.")
        return

    if preset_name is None:
        preset_name = cfg.get("default_preset", "평일")

    presets = cfg.get("presets", {})
    if preset_name not in presets:
        print(f"프리셋 '{preset_name}'이 없습니다.")
        print(f"사용 가능: {', '.join(presets.keys())}")
        return

    preset = presets[preset_name]
    desc = preset.get("description", "")

    print("=" * 50)
    print(f"  출근 루틴 실행: {preset_name}")
    if desc:
        print(f"  {desc}")
    print("=" * 50)
    print()

    total = (len(preset.get("programs", []))
             + len(preset.get("websites", []))
             + len(preset.get("folders", [])))
    count = 0

    # 1. 프로그램 실행
    for item in preset.get("programs", []):
        count += 1
        path = expand_path(item["path"])
        comment = item.get("comment", path)
        delay = item.get("delay", 1)

        print(f"  [{count}/{total}] 프로그램: {comment}")
        try:
            if path.endswith(":"):
                # URI 스킴 (ms-teams:, slack: 등)
                os.startfile(path)
            elif os.path.isfile(path):
                subprocess.Popen(path, shell=True)
            else:
                # 프로그램 이름으로 시도 (PATH에 있는 경우)
                subprocess.Popen(f"start {path}", shell=True)
        except Exception as e:
            print(f"    → 실패: {e}")

        if delay > 0:
            time.sleep(delay)

    # 2. 웹사이트 열기
    for item in preset.get("websites", []):
        count += 1
        url = item["url"]
        comment = item.get("comment", url)
        delay = item.get("delay", 0.5)

        print(f"  [{count}/{total}] 웹사이트: {comment}")
        try:
            webbrowser.open(url)
        except Exception as e:
            print(f"    → 실패: {e}")

        if delay > 0:
            time.sleep(delay)

    # 3. 폴더 열기
    for item in preset.get("folders", []):
        count += 1
        path = expand_path(item["path"])
        comment = item.get("comment", path)

        print(f"  [{count}/{total}] 폴더: {comment}")
        try:
            os.startfile(path)
        except Exception as e:
            print(f"    → 실패: {e}")

        time.sleep(0.3)

    print()
    print(f"  완료! {total}개 항목을 실행했습니다.")
    print(f"  시간: {datetime.now().strftime('%H:%M:%S')}")


# ── 대화형 설정 ───────────────────────────────────────

def interactive_setup():
    print("=" * 50)
    print("  출근 루틴 설정")
    print("=" * 50)
    print()

    cfg = load_config() or {"default_preset": "", "presets": {}}

    preset_name = input("프리셋 이름 (예: 평일, 회의날): ").strip()
    if not preset_name:
        preset_name = "기본"

    desc = input("설명 (선택): ").strip()

    preset = {"description": desc, "programs": [], "websites": [], "folders": []}

    # 프로그램
    print("\n--- 실행할 프로그램 (빈 줄로 종료) ---")
    print("  예: C:\\Program Files\\KakaoTalk\\KakaoTalk.exe")
    print("  예: outlook")
    print("  예: ms-teams:")
    while True:
        path = input("  프로그램 경로: ").strip()
        if not path:
            break
        comment = input("  설명 (선택): ").strip() or path
        preset["programs"].append({"path": path, "delay": 1, "comment": comment})

    # 웹사이트
    print("\n--- 열 웹사이트 (빈 줄로 종료) ---")
    while True:
        url = input("  URL: ").strip()
        if not url:
            break
        if not url.startswith("http"):
            url = "https://" + url
        comment = input("  설명 (선택): ").strip() or url
        preset["websites"].append({"url": url, "delay": 0.5, "comment": comment})

    # 폴더
    print("\n--- 열 폴더 (빈 줄로 종료) ---")
    while True:
        path = input("  폴더 경로: ").strip()
        if not path:
            break
        comment = input("  설명 (선택): ").strip() or path
        preset["folders"].append({"path": path, "comment": comment})

    cfg["presets"][preset_name] = preset
    if not cfg["default_preset"]:
        cfg["default_preset"] = preset_name

    save_config(cfg)
    print(f"\n설정 저장 완료! → {CONFIG_FILE}")
    print(f"실행하려면: python morning_routine.py --preset {preset_name}")


def list_presets():
    cfg = load_config()
    if not cfg:
        print("설정 파일이 없습니다.")
        return

    default = cfg.get("default_preset", "")
    print("프리셋 목록:")
    print()

    for name, preset in cfg.get("presets", {}).items():
        marker = " (기본)" if name == default else ""
        desc = preset.get("description", "")
        n_prog = len(preset.get("programs", []))
        n_web = len(preset.get("websites", []))
        n_fold = len(preset.get("folders", []))

        print(f"  {name}{marker}")
        if desc:
            print(f"    {desc}")
        print(f"    프로그램 {n_prog}개 | 웹사이트 {n_web}개 | 폴더 {n_fold}개")
        print()


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="아침 출근 루틴 원클릭 세팅")
    parser.add_argument("action", nargs="?", default="run",
                        choices=["run", "setup", "list", "edit", "sample"],
                        help="실행할 동작")
    parser.add_argument("--preset", "-p", help="사용할 프리셋 이름")

    args = parser.parse_args()

    if args.action == "run":
        if not CONFIG_FILE.exists():
            print("설정 파일이 없습니다. 샘플을 생성합니다...")
            save_config(SAMPLE_CONFIG)
            print(f"샘플 설정 생성 → {CONFIG_FILE}")
            print("파일을 수정한 뒤 다시 실행하세요.")
            print("또는 'setup' 명령으로 대화형 설정을 할 수 있습니다.")
            return

        run_routine(args.preset)

    elif args.action == "setup":
        interactive_setup()

    elif args.action == "list":
        list_presets()

    elif args.action == "edit":
        if not CONFIG_FILE.exists():
            save_config(SAMPLE_CONFIG)
        os.startfile(str(CONFIG_FILE))

    elif args.action == "sample":
        save_config(SAMPLE_CONFIG)
        print(f"샘플 설정 생성 → {CONFIG_FILE}")


if __name__ == "__main__":
    main()
