"""
공지/안내문 멀티채널 동시 발송 도구

마크다운으로 한 번 작성하면 이메일 + 슬랙 + 텍스트로 자동 변환해서 발송합니다.

사용법:
  python multi_sender.py send 공지.md                   # 설정된 모든 채널로 발송
  python multi_sender.py send 공지.md --channel email    # 이메일만 발송
  python multi_sender.py send 공지.md --channel slack    # 슬랙만 발송
  python multi_sender.py preview 공지.md                 # 발송 미리보기
  python multi_sender.py setup                           # 대화형 설정
  python multi_sender.py history                         # 발송 이력 조회
  python multi_sender.py sample                          # 샘플 공지 생성
"""

import os
import sys
import json
import re
import smtplib
import argparse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False


CONFIG_FILE = Path(__file__).parent / "config.json"
HISTORY_FILE = Path(__file__).parent / "send_history.json"

DEFAULT_CONFIG = {
    "email": {
        "enabled": False,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "sender": "",
        "password": "",
        "recipient_groups": {
            "전체": ["all@company.com"],
            "팀": ["team@company.com"],
        }
    },
    "slack": {
        "enabled": False,
        "webhooks": {
            "일반": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
            "긴급": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL2",
        }
    },
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def load_history() -> list:
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history_entry(entry: dict):
    history = load_history()
    history.append(entry)
    # 최근 100건만 유지
    history = history[-100:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


# ── 포맷 변환 ─────────────────────────────────────────

def md_to_html(md_text: str) -> str:
    """마크다운 → HTML"""
    if HAS_MARKDOWN:
        html_body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    else:
        # 간단한 수동 변환
        html_body = md_text
        html_body = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html_body, flags=re.MULTILINE)
        html_body = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html_body, flags=re.MULTILINE)
        html_body = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html_body, flags=re.MULTILINE)
        html_body = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html_body)
        html_body = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html_body)
        html_body = re.sub(r'^- (.+)$', r'<li>\1</li>', html_body, flags=re.MULTILINE)
        html_body = html_body.replace('\n\n', '</p><p>')
        html_body = f'<p>{html_body}</p>'

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
body {{ font-family: '맑은 고딕', sans-serif; line-height: 1.6; color: #333; max-width: 700px; margin: 20px auto; }}
h1, h2, h3 {{ color: #1a73e8; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background: #f5f5f5; }}
</style>
</head><body>{html_body}</body></html>"""


def md_to_slack(md_text: str) -> str:
    """마크다운 → Slack mrkdwn"""
    text = md_text
    # 헤더 변환
    text = re.sub(r'^### (.+)$', r'*\1*', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$', r'*\1*', text, flags=re.MULTILINE)
    text = re.sub(r'^# (.+)$', r'*\1*', text, flags=re.MULTILINE)
    # 링크 변환 [text](url) → <url|text>
    text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<\2|\1>', text)
    return text


def md_to_plaintext(md_text: str) -> str:
    """마크다운 → 플레인 텍스트"""
    text = md_text
    text = re.sub(r'^#{1,3}\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    return text


def extract_title(md_text: str) -> str:
    """마크다운 첫 번째 헤딩을 제목으로 추출"""
    match = re.search(r'^#\s+(.+)$', md_text, re.MULTILINE)
    if match:
        return match.group(1).strip()
    # 첫 줄 사용
    first_line = md_text.strip().split('\n')[0]
    return first_line[:50]


# ── 발송 ──────────────────────────────────────────────

def send_email(cfg: dict, subject: str, html_content: str, group: str = "전체") -> bool:
    """이메일 발송"""
    email_cfg = cfg["email"]
    if not email_cfg["enabled"]:
        print("  [이메일] 비활성화 상태. config.json에서 enabled를 true로 변경하세요.")
        return False

    recipients = email_cfg["recipient_groups"].get(group, [])
    if not recipients:
        print(f"  [이메일] 수신자 그룹 '{group}'이 없습니다.")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = email_cfg["sender"]
        msg["To"] = ", ".join(recipients)

        msg.attach(MIMEText(html_content, "html", "utf-8"))

        with smtplib.SMTP(email_cfg["smtp_server"], email_cfg["smtp_port"]) as server:
            server.starttls()
            server.login(email_cfg["sender"], email_cfg["password"])
            server.send_message(msg)

        print(f"  [이메일] 발송 완료 → {group} ({len(recipients)}명)")
        return True

    except Exception as e:
        print(f"  [이메일] 발송 실패: {e}")
        return False


def send_slack(cfg: dict, text: str, channel: str = "일반") -> bool:
    """슬랙 웹훅 발송"""
    if not HAS_REQUESTS:
        print("  [슬랙] requests 패키지 필요: pip install requests")
        return False

    slack_cfg = cfg["slack"]
    if not slack_cfg["enabled"]:
        print("  [슬랙] 비활성화 상태. config.json에서 enabled를 true로 변경하세요.")
        return False

    webhook_url = slack_cfg["webhooks"].get(channel)
    if not webhook_url or "YOUR" in webhook_url:
        print(f"  [슬랙] 채널 '{channel}'의 웹훅 URL이 설정되지 않았습니다.")
        return False

    try:
        payload = {"text": text}
        resp = requests.post(webhook_url, json=payload, timeout=10)
        if resp.status_code == 200:
            print(f"  [슬랙] 발송 완료 → {channel}")
            return True
        else:
            print(f"  [슬랙] 발송 실패 (HTTP {resp.status_code})")
            return False
    except Exception as e:
        print(f"  [슬랙] 발송 실패: {e}")
        return False


# ── 명령 처리 ─────────────────────────────────────────

def cmd_send(args):
    """발송 실행"""
    md_path = Path(args.file)
    if not md_path.exists():
        print(f"파일이 없습니다: {md_path}")
        return

    md_text = md_path.read_text(encoding="utf-8")
    title = extract_title(md_text)
    cfg = load_config()

    print("=" * 50)
    print(f"  공지 발송: {title}")
    print("=" * 50)
    print()

    channels = args.channel if args.channel else ["email", "slack"]
    if isinstance(channels, str):
        channels = [channels]

    results = {}

    if "email" in channels:
        html = md_to_html(md_text)
        group = args.group or "전체"
        results["email"] = send_email(cfg, f"[공지] {title}", html, group)

    if "slack" in channels:
        slack_text = md_to_slack(md_text)
        slack_channel = args.slack_channel or "일반"
        results["slack"] = send_slack(cfg, slack_text, slack_channel)

    # 발송 이력 저장
    save_history_entry({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "title": title,
        "file": str(md_path),
        "channels": channels,
        "results": {k: "성공" if v else "실패" for k, v in results.items()},
    })

    print(f"\n발송 이력이 저장되었습니다.")


def cmd_preview(args):
    """발송 미리보기"""
    md_path = Path(args.file)
    if not md_path.exists():
        print(f"파일이 없습니다: {md_path}")
        return

    md_text = md_path.read_text(encoding="utf-8")
    title = extract_title(md_text)

    print("=" * 50)
    print(f"  미리보기: {title}")
    print("=" * 50)

    print("\n─── 이메일 (HTML) ───")
    print(md_to_html(md_text)[:500])
    print("...")

    print("\n─── 슬랙 ───")
    print(md_to_slack(md_text))

    print("\n─── 텍스트 ───")
    print(md_to_plaintext(md_text))


def cmd_history(args):
    """발송 이력 조회"""
    history = load_history()

    if not history:
        print("발송 이력이 없습니다.")
        return

    print("발송 이력 (최근 20건):")
    print()

    for entry in history[-20:]:
        ts = entry.get("timestamp", "?")
        title = entry.get("title", "?")
        channels = ", ".join(entry.get("channels", []))
        results = entry.get("results", {})
        result_str = " / ".join(f"{k}: {v}" for k, v in results.items())

        print(f"  [{ts}] {title}")
        print(f"    채널: {channels} | {result_str}")
        print()


def cmd_setup(args):
    """대화형 설정"""
    cfg = load_config()

    print("=" * 50)
    print("  멀티채널 발송 설정")
    print("=" * 50)
    print()

    # 이메일
    print("--- 이메일 설정 ---")
    yn = input("이메일 발송 사용? (y/n): ").strip().lower()
    if yn == "y":
        cfg["email"]["enabled"] = True
        cfg["email"]["smtp_server"] = input(f"SMTP 서버 [{cfg['email']['smtp_server']}]: ").strip() or cfg["email"]["smtp_server"]
        cfg["email"]["smtp_port"] = int(input(f"SMTP 포트 [{cfg['email']['smtp_port']}]: ").strip() or cfg["email"]["smtp_port"])
        cfg["email"]["sender"] = input("발신 이메일: ").strip() or cfg["email"]["sender"]
        cfg["email"]["password"] = input("비밀번호 (앱 비밀번호): ").strip() or cfg["email"]["password"]

    print()

    # 슬랙
    print("--- 슬랙 설정 ---")
    yn = input("슬랙 발송 사용? (y/n): ").strip().lower()
    if yn == "y":
        cfg["slack"]["enabled"] = True
        webhook = input("웹훅 URL: ").strip()
        if webhook:
            name = input("채널 이름 (예: 일반): ").strip() or "일반"
            cfg["slack"]["webhooks"][name] = webhook

    save_config(cfg)
    print(f"\n설정 저장 완료 → {CONFIG_FILE}")


def cmd_sample(args):
    """샘플 공지문 생성"""
    sample_md = """# 5월 사내 워크숍 안내

안녕하세요, 경영지원팀입니다.

## 일시 및 장소
- **일시:** 2024년 5월 24일(금) 14:00 ~ 17:00
- **장소:** 본사 3층 대회의실

## 주요 안건
1. 상반기 성과 리뷰
2. 하반기 목표 설정
3. 팀빌딩 활동

## 준비 사항
- 각 팀별 상반기 성과 요약 자료 (1페이지)
- 하반기 핵심 목표 3가지

## 참고
- 당일 **14시까지** 착석 부탁드립니다.
- 주차는 B2 지하주차장을 이용해 주세요.
- 문의: 경영지원팀 내선 1234
"""
    output = Path(__file__).parent / "sample_notice.md"
    output.write_text(sample_md, encoding="utf-8")
    print(f"샘플 공지문 생성 → {output}")
    save_config(load_config())
    print(f"설정 파일 생성 → {CONFIG_FILE}")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="멀티채널 공지 발송 도구")
    sub = parser.add_subparsers(dest="command")

    # send
    s = sub.add_parser("send", help="공지 발송")
    s.add_argument("file", help="마크다운 파일 경로")
    s.add_argument("--channel", action="append", help="발송 채널 (email, slack)")
    s.add_argument("--group", help="이메일 수신자 그룹")
    s.add_argument("--slack-channel", help="슬랙 채널")

    # preview
    p = sub.add_parser("preview", help="발송 미리보기")
    p.add_argument("file", help="마크다운 파일 경로")

    # history
    sub.add_parser("history", help="발송 이력 조회")

    # setup
    sub.add_parser("setup", help="대화형 설정")

    # sample
    sub.add_parser("sample", help="샘플 공지문 생성")

    args = parser.parse_args()

    if args.command == "send":
        cmd_send(args)
    elif args.command == "preview":
        cmd_preview(args)
    elif args.command == "history":
        cmd_history(args)
    elif args.command == "setup":
        cmd_setup(args)
    elif args.command == "sample":
        cmd_sample(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
