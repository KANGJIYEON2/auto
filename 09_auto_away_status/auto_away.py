"""
자리비움 자동 응답 + 상태 동기화

PC 비활동/시간대 감지 → 메신저 상태 자동 변경 + 로그 기록

사용법:
  python auto_away.py                    # 기본 모드로 실행
  python auto_away.py --idle-minutes 3   # 3분 비활동 시 자리비움
  python auto_away.py setup              # 대화형 설정
  python auto_away.py log                # 상태 변경 이력 보기
  python auto_away.py test               # Slack 연동 테스트
"""

import os
import sys
import json
import time
import ctypes
import threading
import argparse
from datetime import datetime, timedelta
from pathlib import Path

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


CONFIG_FILE = Path(__file__).parent / "config.json"
LOG_FILE = Path(__file__).parent / "status_log.json"

DEFAULT_CONFIG = {
    "idle_minutes": 5,
    "check_interval_seconds": 30,
    "slack": {
        "enabled": False,
        "token": "",
        "default_emoji": ":computer:",
    },
    "time_rules": [
        {"start": "12:00", "end": "13:00", "status": "점심시간", "emoji": ":bento:"},
        {"start": "18:00", "end": "23:59", "status": "퇴근", "emoji": ":house:"},
        {"start": "00:00", "end": "08:59", "status": "퇴근", "emoji": ":house:"},
    ],
    "idle_status": "자리비움",
    "idle_emoji": ":away:",
    "active_status": "",
    "active_emoji": ":computer:",
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, v)
        return cfg
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ── Windows 비활동 감지 ───────────────────────────────

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_seconds() -> float:
    """마지막 입력 이후 경과 시간 (초)"""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
    return millis / 1000.0


# ── Slack API ─────────────────────────────────────────

def set_slack_status(token: str, text: str, emoji: str = "") -> bool:
    """Slack 상태 설정"""
    if not HAS_REQUESTS or not token:
        return False

    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        }
        payload = {
            "profile": {
                "status_text": text,
                "status_emoji": emoji,
                "status_expiration": 0,
            }
        }
        resp = requests.post(
            "https://slack.com/api/users.profile.set",
            headers=headers,
            json=payload,
            timeout=10,
        )
        data = resp.json()
        return data.get("ok", False)
    except Exception as e:
        print(f"  [Slack 오류] {e}")
        return False


def set_slack_presence(token: str, presence: str) -> bool:
    """Slack 프레즌스 설정 (auto/away)"""
    if not HAS_REQUESTS or not token:
        return False

    try:
        headers = {"Authorization": f"Bearer {token}"}
        resp = requests.post(
            "https://slack.com/api/users.setPresence",
            headers=headers,
            data={"presence": presence},
            timeout=10,
        )
        return resp.json().get("ok", False)
    except Exception:
        return False


# ── 로그 ──────────────────────────────────────────────

def log_status_change(from_status: str, to_status: str, reason: str):
    """상태 변경 로그 기록"""
    logs = []
    if LOG_FILE.exists():
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            logs = json.load(f)

    logs.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "from": from_status,
        "to": to_status,
        "reason": reason,
    })

    # 최근 500건만 유지
    logs = logs[-500:]

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


def show_log():
    """로그 출력"""
    if not LOG_FILE.exists():
        print("로그가 없습니다.")
        return

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        logs = json.load(f)

    print("상태 변경 이력 (최근 30건):")
    print()

    for entry in logs[-30:]:
        ts = entry["timestamp"]
        fr = entry["from"] or "(없음)"
        to = entry["to"] or "(없음)"
        reason = entry["reason"]
        print(f"  [{ts}] {fr} → {to}  ({reason})")


# ── 메인 감시 루프 ────────────────────────────────────

class StatusMonitor:
    def __init__(self, config: dict):
        self.config = config
        self.current_status = "활성"
        self.running = True

    def get_time_based_status(self) -> tuple:
        """시간대 기반 상태 확인"""
        now = datetime.now().strftime("%H:%M")

        for rule in self.config.get("time_rules", []):
            if rule["start"] <= now <= rule["end"]:
                return rule["status"], rule.get("emoji", "")

        return None, None

    def update_status(self, new_status: str, emoji: str, reason: str):
        """상태 업데이트"""
        if new_status == self.current_status:
            return

        old = self.current_status
        self.current_status = new_status

        ts = datetime.now().strftime("%H:%M:%S")
        print(f"  [{ts}] {old} → {new_status}  ({reason})")

        # Slack 업데이트
        if self.config["slack"]["enabled"]:
            token = self.config["slack"]["token"]
            set_slack_status(token, new_status, emoji)

            if new_status in ["자리비움", "퇴근"]:
                set_slack_presence(token, "away")
            else:
                set_slack_presence(token, "auto")

        # 로그 기록
        log_status_change(old, new_status, reason)

    def run(self):
        idle_min = self.config["idle_minutes"]
        interval = self.config["check_interval_seconds"]

        print("=" * 50)
        print("  자리비움 자동 감지 실행 중")
        print("=" * 50)
        print()
        print(f"  비활동 기준: {idle_min}분")
        print(f"  체크 간격: {interval}초")
        print(f"  Slack 연동: {'켜짐' if self.config['slack']['enabled'] else '꺼짐'}")
        print()
        print("  Ctrl+C로 종료")
        print()

        try:
            while self.running:
                # 1. 시간대 규칙 체크
                time_status, time_emoji = self.get_time_based_status()
                if time_status:
                    self.update_status(time_status, time_emoji, "시간대 규칙")
                    time.sleep(interval)
                    continue

                # 2. 비활동 체크
                idle_sec = get_idle_seconds()
                idle_minutes = idle_sec / 60

                if idle_minutes >= idle_min:
                    self.update_status(
                        self.config["idle_status"],
                        self.config["idle_emoji"],
                        f"비활동 {idle_minutes:.0f}분"
                    )
                else:
                    if self.current_status != "활성":
                        self.update_status(
                            self.config.get("active_status", "") or "활성",
                            self.config.get("active_emoji", ":computer:"),
                            "입력 감지 (복귀)"
                        )

                time.sleep(interval)

        except KeyboardInterrupt:
            print("\n종료합니다.")
            # 상태 초기화
            if self.config["slack"]["enabled"]:
                token = self.config["slack"]["token"]
                set_slack_status(token, "", "")
                set_slack_presence(token, "auto")


# ── 설정 ──────────────────────────────────────────────

def interactive_setup():
    cfg = load_config()

    print("=" * 50)
    print("  자리비움 자동 감지 설정")
    print("=" * 50)
    print()

    cfg["idle_minutes"] = int(input(f"비활동 기준(분) [{cfg['idle_minutes']}]: ").strip() or cfg["idle_minutes"])

    print("\n--- Slack 설정 ---")
    yn = input("Slack 연동? (y/n): ").strip().lower()
    if yn == "y":
        cfg["slack"]["enabled"] = True
        cfg["slack"]["token"] = input("Slack User OAuth Token (xoxp-...): ").strip() or cfg["slack"]["token"]
        print("  필요한 권한: users.profile:write, users:write")
    else:
        cfg["slack"]["enabled"] = False

    print("\n--- 시간대 규칙 ---")
    print(f"  현재 규칙: {len(cfg['time_rules'])}개")
    for r in cfg["time_rules"]:
        print(f"    {r['start']}~{r['end']}: {r['status']}")

    yn = input("\n규칙 수정? (y/n): ").strip().lower()
    if yn == "y":
        cfg["time_rules"] = []
        print("  규칙 입력 (빈 줄로 종료)")
        print("  형식: 시작 종료 상태 (예: 12:00 13:00 점심시간)")
        while True:
            line = input("  > ").strip()
            if not line:
                break
            parts = line.split()
            if len(parts) >= 3:
                cfg["time_rules"].append({
                    "start": parts[0],
                    "end": parts[1],
                    "status": " ".join(parts[2:]),
                    "emoji": "",
                })

    save_config(cfg)
    print(f"\n설정 저장 → {CONFIG_FILE}")


def test_slack():
    """Slack 연동 테스트"""
    cfg = load_config()
    if not cfg["slack"]["enabled"] or not cfg["slack"]["token"]:
        print("Slack이 설정되지 않았습니다. setup을 먼저 실행하세요.")
        return

    print("Slack 상태 테스트...")
    ok = set_slack_status(cfg["slack"]["token"], "테스트 중", ":test_tube:")
    if ok:
        print("  상태 설정 성공!")
        time.sleep(3)
        set_slack_status(cfg["slack"]["token"], "", "")
        print("  상태 초기화 완료")
    else:
        print("  실패. 토큰과 권한을 확인하세요.")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="자리비움 자동 감지 도구")
    parser.add_argument("action", nargs="?", default="run",
                        choices=["run", "setup", "log", "test"],
                        help="실행 동작")
    parser.add_argument("--idle-minutes", type=int, help="비활동 기준(분)")

    args = parser.parse_args()

    if args.action == "run":
        cfg = load_config()
        if args.idle_minutes:
            cfg["idle_minutes"] = args.idle_minutes
        if not CONFIG_FILE.exists():
            save_config(cfg)

        monitor = StatusMonitor(cfg)
        monitor.run()

    elif args.action == "setup":
        interactive_setup()

    elif args.action == "log":
        show_log()

    elif args.action == "test":
        test_slack()


if __name__ == "__main__":
    main()
