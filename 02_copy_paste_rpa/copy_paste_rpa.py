"""
복붙 노가다 자동화 (경량 RPA)

사내 시스템에서 데이터 복사 → 엑셀 붙여넣기 반복 작업을 자동화합니다.

사용법:
  python copy_paste_rpa.py record -o 시나리오.json      # 매크로 녹화
  python copy_paste_rpa.py play 시나리오.json            # 매크로 재생
  python copy_paste_rpa.py play 시나리오.json --speed 2  # 2배속 재생
  python copy_paste_rpa.py sample                        # 샘플 시나리오 생성
  python copy_paste_rpa.py mouse                         # 마우스 좌표 확인 모드

단축키:
  녹화 중 F9  → 녹화 중지 및 저장
  재생 중 ESC → 긴급 중지
"""

import json
import time
import sys
import argparse
import threading
from datetime import datetime
from pathlib import Path

try:
    import pyautogui
    pyautogui.FAILSAFE = True  # 마우스를 좌상단으로 → 긴급 중지
    pyautogui.PAUSE = 0.1
except ImportError:
    print("[오류] pyautogui가 필요합니다: pip install pyautogui")
    sys.exit(1)

try:
    import pyperclip
except ImportError:
    print("[오류] pyperclip이 필요합니다: pip install pyperclip")
    sys.exit(1)

try:
    from pynput import mouse, keyboard
except ImportError:
    print("[오류] pynput이 필요합니다: pip install pynput")
    sys.exit(1)

try:
    from openpyxl import Workbook, load_workbook
except ImportError:
    print("[경고] openpyxl 없음. 엑셀 연동 비활성화. pip install openpyxl")
    Workbook = None


# ── 시나리오 녹화 ─────────────────────────────────────

class ScenarioRecorder:
    """마우스 클릭과 키보드 입력을 기록해서 JSON으로 저장"""

    def __init__(self):
        self.actions = []
        self.recording = False
        self.last_time = None

    def start(self, output_path: str):
        self.actions = []
        self.recording = True
        self.last_time = time.time()

        print("=" * 50)
        print("  매크로 녹화 시작")
        print("=" * 50)
        print()
        print("  마우스 클릭, 키보드 입력이 기록됩니다.")
        print("  F9 키를 누르면 녹화가 종료됩니다.")
        print()

        mouse_listener = mouse.Listener(on_click=self._on_click)
        key_listener = keyboard.Listener(on_press=self._on_key)

        mouse_listener.start()
        key_listener.start()

        try:
            while self.recording:
                time.sleep(0.1)
        except KeyboardInterrupt:
            self.recording = False

        mouse_listener.stop()
        key_listener.stop()

        # 저장
        scenario = {
            "name": Path(output_path).stem,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "actions": self.actions
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(scenario, f, ensure_ascii=False, indent=2)

        print(f"\n녹화 완료! {len(self.actions)}개 액션 저장 → {output_path}")

    def _get_delay(self) -> float:
        now = time.time()
        delay = round(now - self.last_time, 2)
        self.last_time = now
        return delay

    def _on_click(self, x, y, button, pressed):
        if not self.recording or not pressed:
            return

        action = {
            "type": "click",
            "x": x,
            "y": y,
            "button": button.name,
            "delay": self._get_delay()
        }
        self.actions.append(action)
        print(f"  [기록] 클릭 ({x}, {y}) {button.name}")

    def _on_key(self, key):
        if not self.recording:
            return

        # F9로 녹화 중지
        if key == keyboard.Key.f9:
            self.recording = False
            return

        delay = self._get_delay()

        try:
            char = key.char
            action = {"type": "key", "key": char, "delay": delay}
            print(f"  [기록] 키 입력: {char}")
        except AttributeError:
            key_name = key.name
            action = {"type": "special_key", "key": key_name, "delay": delay}
            print(f"  [기록] 특수키: {key_name}")

        self.actions.append(action)


# ── 시나리오 재생 ─────────────────────────────────────

class ScenarioPlayer:
    """JSON 시나리오를 읽어서 자동 실행"""

    def __init__(self):
        self.stop_flag = False
        self._setup_emergency_stop()

    def _setup_emergency_stop(self):
        """ESC 키로 긴급 중지"""
        def on_press(key):
            if key == keyboard.Key.esc:
                self.stop_flag = True
                print("\n[긴급 중지] ESC 감지! 재생을 중단합니다.")
                return False

        self.stop_listener = keyboard.Listener(on_press=on_press)

    def play(self, scenario_path: str, speed: float = 1.0, excel_output: str = None):
        # 시나리오 로드
        with open(scenario_path, "r", encoding="utf-8") as f:
            scenario = json.load(f)

        actions = scenario["actions"]
        print(f"시나리오: {scenario.get('name', '이름없음')}")
        print(f"액션 수: {len(actions)}개")
        print(f"재생 속도: {speed}배")
        print()

        # 3초 카운트다운
        print("재생 시작까지:")
        for i in range(3, 0, -1):
            print(f"  {i}초...")
            time.sleep(1)
        print("  시작!")
        print()

        # ESC 감지 시작
        self.stop_listener.start()
        clipboard_data = []

        for i, action in enumerate(actions):
            if self.stop_flag:
                break

            delay = action.get("delay", 0.5) / speed
            if delay > 0:
                time.sleep(delay)

            action_type = action["type"]

            if action_type == "click":
                x, y = action["x"], action["y"]
                button = action.get("button", "left")
                pyautogui.click(x, y, button=button)
                print(f"  [{i+1}/{len(actions)}] 클릭 ({x}, {y})")

            elif action_type == "double_click":
                x, y = action["x"], action["y"]
                pyautogui.doubleClick(x, y)
                print(f"  [{i+1}/{len(actions)}] 더블클릭 ({x}, {y})")

            elif action_type == "key":
                pyautogui.press(action["key"])
                print(f"  [{i+1}/{len(actions)}] 키: {action['key']}")

            elif action_type == "special_key":
                pyautogui.press(action["key"])
                print(f"  [{i+1}/{len(actions)}] 특수키: {action['key']}")

            elif action_type == "type":
                text = action["text"]
                pyautogui.typewrite(text) if text.isascii() else pyperclip_type(text)
                print(f"  [{i+1}/{len(actions)}] 입력: {text[:30]}...")

            elif action_type == "hotkey":
                keys = action["keys"]
                pyautogui.hotkey(*keys)
                print(f"  [{i+1}/{len(actions)}] 단축키: {'+'.join(keys)}")

            elif action_type == "copy":
                pyautogui.hotkey("ctrl", "c")
                time.sleep(0.3)
                copied = pyperclip.paste()
                clipboard_data.append(copied)
                print(f"  [{i+1}/{len(actions)}] 복사: {copied[:50]}...")

            elif action_type == "paste":
                text = action.get("text", "")
                if text:
                    pyperclip.copy(text)
                pyautogui.hotkey("ctrl", "v")
                print(f"  [{i+1}/{len(actions)}] 붙여넣기")

            elif action_type == "wait":
                wait_time = action.get("seconds", 1)
                time.sleep(wait_time)
                print(f"  [{i+1}/{len(actions)}] 대기 {wait_time}초")

            elif action_type == "excel_write":
                if Workbook and excel_output:
                    cell = action.get("cell", "A1")
                    value = action.get("value", "")
                    # clipboard_data 참조
                    if value == "$clipboard" and clipboard_data:
                        value = clipboard_data[-1]
                    print(f"  [{i+1}/{len(actions)}] 엑셀 {cell} ← {value[:30]}...")

            elif action_type == "scroll":
                amount = action.get("amount", -3)
                pyautogui.scroll(amount)
                print(f"  [{i+1}/{len(actions)}] 스크롤 {amount}")

        # 엑셀 저장
        if Workbook and excel_output and clipboard_data:
            self._save_to_excel(actions, clipboard_data, excel_output)

        self.stop_listener.stop()

        if self.stop_flag:
            print("\n재생이 중단되었습니다.")
        else:
            print(f"\n재생 완료! (총 {len(actions)}개 액션)")

    def _save_to_excel(self, actions, clipboard_data, output_path):
        """복사된 데이터를 엑셀에 저장"""
        try:
            wb = load_workbook(output_path)
            ws = wb.active
        except FileNotFoundError:
            wb = Workbook()
            ws = wb.active
            ws.title = "자동수집"

        excel_actions = [a for a in actions if a["type"] == "excel_write"]

        if excel_actions:
            for action in excel_actions:
                cell = action.get("cell", "A1")
                value = action.get("value", "")
                if value == "$clipboard" and clipboard_data:
                    value = clipboard_data.pop(0)
                ws[cell] = value
        else:
            # excel_write 액션이 없으면 복사 데이터를 순서대로 A열에 기록
            for i, data in enumerate(clipboard_data, 1):
                ws[f"A{i}"] = data

        wb.save(output_path)
        print(f"엑셀 저장 완료 → {output_path}")


def pyperclip_type(text: str):
    """한글 등 비ASCII 텍스트 입력 (클립보드 경유)"""
    backup = pyperclip.paste()
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.2)
    pyperclip.copy(backup)


# ── 마우스 좌표 확인 ──────────────────────────────────

def mouse_position_mode():
    """마우스 좌표를 실시간 표시 (시나리오 작성 시 좌표 확인용)"""
    print("=" * 50)
    print("  마우스 좌표 확인 모드")
    print("=" * 50)
    print()
    print("  마우스를 움직이면 좌표가 표시됩니다.")
    print("  Ctrl+C로 종료")
    print()

    try:
        while True:
            x, y = pyautogui.position()
            print(f"\r  좌표: ({x:>5}, {y:>5})", end="", flush=True)
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\n종료.")


# ── 샘플 시나리오 ─────────────────────────────────────

def create_sample():
    """샘플 시나리오 JSON 생성"""
    sample = {
        "name": "샘플_ERP_데이터_복사",
        "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "description": "ERP에서 데이터를 복사해서 엑셀에 붙여넣는 예시",
        "actions": [
            {"type": "wait", "seconds": 1, "delay": 0, "_설명": "시작 대기"},
            {"type": "click", "x": 500, "y": 300, "button": "left", "delay": 0.5, "_설명": "ERP 입력 필드 클릭"},
            {"type": "type", "text": "2024-01", "delay": 0.3, "_설명": "조회 조건 입력"},
            {"type": "hotkey", "keys": ["enter"], "delay": 0.5, "_설명": "조회 실행"},
            {"type": "wait", "seconds": 2, "delay": 0, "_설명": "조회 결과 로딩 대기"},
            {"type": "click", "x": 200, "y": 400, "button": "left", "delay": 0.5, "_설명": "첫 번째 셀 클릭"},
            {"type": "copy", "delay": 0.3, "_설명": "데이터 복사"},
            {"type": "excel_write", "cell": "A1", "value": "$clipboard", "delay": 0, "_설명": "엑셀 A1에 저장"},
            {"type": "click", "x": 200, "y": 420, "button": "left", "delay": 0.5, "_설명": "두 번째 셀 클릭"},
            {"type": "copy", "delay": 0.3, "_설명": "데이터 복사"},
            {"type": "excel_write", "cell": "A2", "value": "$clipboard", "delay": 0, "_설명": "엑셀 A2에 저장"},
        ]
    }

    output = "sample_scenario.json"
    with open(output, "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False, indent=2)

    print(f"샘플 시나리오 생성 → {output}")
    print("이 파일을 열어서 좌표와 동작을 수정한 뒤 play로 실행하세요.")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="복붙 노가다 자동화 (경량 RPA)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  %(prog)s record -o my_macro.json     녹화
  %(prog)s play my_macro.json          재생
  %(prog)s play my_macro.json -s 2     2배속 재생
  %(prog)s play my_macro.json -e out.xlsx  재생 + 엑셀 저장
  %(prog)s sample                      샘플 시나리오 생성
  %(prog)s mouse                       마우스 좌표 확인
        """
    )

    sub = parser.add_subparsers(dest="command")

    # record
    rec = sub.add_parser("record", help="매크로 녹화")
    rec.add_argument("-o", "--output", default="recorded_scenario.json", help="저장 경로")

    # play
    play = sub.add_parser("play", help="매크로 재생")
    play.add_argument("scenario", help="시나리오 JSON 파일")
    play.add_argument("-s", "--speed", type=float, default=1.0, help="재생 속도 배율")
    play.add_argument("-e", "--excel", help="엑셀 출력 파일 경로")

    # sample
    sub.add_parser("sample", help="샘플 시나리오 생성")

    # mouse
    sub.add_parser("mouse", help="마우스 좌표 확인 모드")

    args = parser.parse_args()

    if args.command == "record":
        recorder = ScenarioRecorder()
        recorder.start(args.output)
    elif args.command == "play":
        player = ScenarioPlayer()
        player.play(args.scenario, speed=args.speed, excel_output=args.excel)
    elif args.command == "sample":
        create_sample()
    elif args.command == "mouse":
        mouse_position_mode()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
