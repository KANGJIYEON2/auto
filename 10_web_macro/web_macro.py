"""
웹 반복 클릭 매크로 도구

사내 웹 시스템에서 반복하는 클릭/조회/다운로드를 자동화합니다.

사용법:
  python web_macro.py play 매크로.json                    # 매크로 실행
  python web_macro.py play 매크로.json --headless          # 백그라운드 실행
  python web_macro.py record -o 매크로.json                # 매크로 녹화 (간단)
  python web_macro.py sample                               # 샘플 매크로 생성
  python web_macro.py validate 매크로.json                 # 매크로 검증
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import (
        TimeoutException, NoSuchElementException, WebDriverException
    )
    HAS_SELENIUM = True
except ImportError:
    HAS_SELENIUM = False

try:
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.chrome.service import Service
    HAS_WDM = True
except ImportError:
    HAS_WDM = False


LOG_DIR = Path(__file__).parent / "logs"


# ── 드라이버 설정 ─────────────────────────────────────

def create_driver(headless: bool = False, download_dir: str = None):
    """Chrome 드라이버 생성"""
    if not HAS_SELENIUM:
        print("[오류] selenium이 필요합니다: pip install selenium")
        sys.exit(1)

    options = webdriver.ChromeOptions()

    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")

    # 다운로드 경로
    if download_dir:
        prefs = {
            "download.default_directory": str(Path(download_dir).resolve()),
            "download.prompt_for_download": False,
        }
        options.add_experimental_option("prefs", prefs)

    # 자동 알림 차단
    options.add_argument("--disable-notifications")

    try:
        if HAS_WDM:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
        else:
            driver = webdriver.Chrome(options=options)
    except WebDriverException as e:
        print(f"[오류] Chrome 드라이버를 찾을 수 없습니다.")
        print(f"  pip install webdriver-manager 를 설치하면 자동 관리됩니다.")
        print(f"  상세: {e}")
        sys.exit(1)

    driver.implicitly_wait(5)
    return driver


# ── 매크로 실행 ───────────────────────────────────────

class MacroPlayer:
    """JSON 매크로 재생"""

    def __init__(self, driver):
        self.driver = driver
        self.variables = {}  # 변수 저장소

    def play(self, macro_path: str):
        with open(macro_path, "r", encoding="utf-8") as f:
            macro = json.load(f)

        actions = macro.get("actions", [])
        name = macro.get("name", Path(macro_path).stem)

        print(f"매크로: {name}")
        print(f"액션: {len(actions)}개")
        print(f"시작: {datetime.now().strftime('%H:%M:%S')}")
        print()

        LOG_DIR.mkdir(exist_ok=True)

        for i, action in enumerate(actions):
            action_type = action.get("type", "")
            desc = action.get("_설명", action.get("description", action_type))

            try:
                self._execute(action)
                print(f"  [{i+1}/{len(actions)}] {desc}")

            except Exception as e:
                print(f"  [{i+1}/{len(actions)}] 실패: {desc}")
                print(f"    오류: {e}")

                # 에러 스크린샷
                screenshot = LOG_DIR / f"error_{datetime.now().strftime('%H%M%S')}.png"
                try:
                    self.driver.save_screenshot(str(screenshot))
                    print(f"    스크린샷: {screenshot}")
                except Exception:
                    pass

                if action.get("stop_on_error", False):
                    print("  중단됨 (stop_on_error)")
                    break

        print(f"\n완료: {datetime.now().strftime('%H:%M:%S')}")

    def _execute(self, action: dict):
        action_type = action["type"]
        delay = action.get("delay", 0)

        if delay > 0:
            time.sleep(delay)

        if action_type == "navigate":
            url = self._resolve(action["url"])
            self.driver.get(url)

        elif action_type == "click":
            element = self._find(action)
            element.click()

        elif action_type == "double_click":
            from selenium.webdriver.common.action_chains import ActionChains
            element = self._find(action)
            ActionChains(self.driver).double_click(element).perform()

        elif action_type == "type":
            element = self._find(action)
            if action.get("clear", True):
                element.clear()
            text = self._resolve(action["text"])
            element.send_keys(text)

        elif action_type == "select":
            element = self._find(action)
            sel = Select(element)
            if "value" in action:
                sel.select_by_value(action["value"])
            elif "text" in action:
                sel.select_by_visible_text(action["text"])
            elif "index" in action:
                sel.select_by_index(action["index"])

        elif action_type == "press":
            key_name = action["key"].upper()
            key = getattr(Keys, key_name, None)
            if key:
                if "selector" in action:
                    element = self._find(action)
                    element.send_keys(key)
                else:
                    webdriver.ActionChains(self.driver).send_keys(key).perform()

        elif action_type == "wait":
            seconds = action.get("seconds", 1)
            time.sleep(seconds)

        elif action_type == "wait_for":
            timeout = action.get("timeout", 10)
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(self._get_locator(action))
            )

        elif action_type == "wait_clickable":
            timeout = action.get("timeout", 10)
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(self._get_locator(action))
            )
            if action.get("click", False):
                element.click()

        elif action_type == "screenshot":
            filename = action.get("filename", f"capture_{datetime.now().strftime('%H%M%S')}.png")
            path = LOG_DIR / filename
            self.driver.save_screenshot(str(path))

        elif action_type == "scroll":
            amount = action.get("amount", 300)
            self.driver.execute_script(f"window.scrollBy(0, {amount})")

        elif action_type == "switch_frame":
            if action.get("default", False):
                self.driver.switch_to.default_content()
            else:
                frame = self._find(action)
                self.driver.switch_to.frame(frame)

        elif action_type == "switch_tab":
            index = action.get("index", -1)
            handles = self.driver.window_handles
            if index == -1:
                self.driver.switch_to.window(handles[-1])
            else:
                self.driver.switch_to.window(handles[index])

        elif action_type == "save_text":
            element = self._find(action)
            var_name = action.get("variable", "text")
            self.variables[var_name] = element.text

        elif action_type == "alert_accept":
            WebDriverWait(self.driver, 5).until(EC.alert_is_present())
            self.driver.switch_to.alert.accept()

        elif action_type == "alert_dismiss":
            WebDriverWait(self.driver, 5).until(EC.alert_is_present())
            self.driver.switch_to.alert.dismiss()

        elif action_type == "execute_js":
            script = action["script"]
            self.driver.execute_script(script)

        elif action_type == "loop":
            count = action.get("count", 1)
            sub_actions = action.get("actions", [])
            for loop_i in range(count):
                self.variables["_loop_index"] = loop_i
                for sub in sub_actions:
                    self._execute(sub)

        elif action_type == "download_wait":
            download_dir = action.get("dir", str(Path.home() / "Downloads"))
            timeout = action.get("timeout", 30)
            self._wait_download(download_dir, timeout)

    def _find(self, action: dict):
        """요소 찾기"""
        locator = self._get_locator(action)
        timeout = action.get("timeout", 10)
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located(locator)
        )

    def _get_locator(self, action: dict) -> tuple:
        """selector → By 튜플"""
        if "xpath" in action:
            return (By.XPATH, action["xpath"])
        elif "css" in action:
            return (By.CSS_SELECTOR, action["css"])
        elif "id" in action:
            return (By.ID, action["id"])
        elif "name" in action:
            return (By.NAME, action["name"])
        elif "class" in action:
            return (By.CLASS_NAME, action["class"])
        elif "tag" in action:
            return (By.TAG_NAME, action["tag"])
        elif "link_text" in action:
            return (By.LINK_TEXT, action["link_text"])
        elif "selector" in action:
            return (By.CSS_SELECTOR, action["selector"])
        raise ValueError("셀렉터가 지정되지 않았습니다")

    def _resolve(self, text: str) -> str:
        """변수 치환: ${변수명}"""
        import re
        def replacer(m):
            key = m.group(1)
            return str(self.variables.get(key, m.group(0)))
        return re.sub(r'\$\{(\w+)\}', replacer, str(text))

    def _wait_download(self, download_dir: str, timeout: int):
        """다운로드 완료 대기 (.crdownload 파일 소멸 대기)"""
        end_time = time.time() + timeout
        while time.time() < end_time:
            downloading = list(Path(download_dir).glob("*.crdownload"))
            if not downloading:
                return
            time.sleep(1)
        print("    [경고] 다운로드 대기 시간 초과")


# ── 간단 녹화 ─────────────────────────────────────────

def record_macro(output: str):
    """대화형 매크로 녹화"""
    print("=" * 50)
    print("  매크로 녹화 (대화형)")
    print("=" * 50)
    print()
    print("  브라우저가 열립니다. 조작할 내용을 하나씩 입력하세요.")
    print("  'done'을 입력하면 저장 후 종료합니다.")
    print()

    driver = create_driver()
    actions = []

    commands_help = """
  사용 가능한 명령:
    go <url>                 URL 이동
    click <css>              요소 클릭
    type <css> <텍스트>      텍스트 입력
    select <css> <텍스트>    드롭다운 선택
    wait <초>                대기
    screenshot               스크린샷
    scroll <픽셀>            스크롤
    done                     저장 후 종료
"""
    print(commands_help)

    try:
        while True:
            cmd = input("  > ").strip()
            if not cmd:
                continue

            parts = cmd.split(maxsplit=2)
            verb = parts[0].lower()

            if verb == "done":
                break

            elif verb == "go" and len(parts) >= 2:
                url = parts[1]
                if not url.startswith("http"):
                    url = "https://" + url
                driver.get(url)
                actions.append({"type": "navigate", "url": url, "_설명": f"{url} 이동"})

            elif verb == "click" and len(parts) >= 2:
                css = parts[1]
                try:
                    driver.find_element(By.CSS_SELECTOR, css).click()
                    actions.append({"type": "click", "css": css, "delay": 0.5, "_설명": f"{css} 클릭"})
                except Exception as e:
                    print(f"    오류: {e}")

            elif verb == "type" and len(parts) >= 3:
                css = parts[1]
                text = parts[2]
                try:
                    el = driver.find_element(By.CSS_SELECTOR, css)
                    el.clear()
                    el.send_keys(text)
                    actions.append({"type": "type", "css": css, "text": text, "delay": 0.3, "_설명": f"{css}에 '{text}' 입력"})
                except Exception as e:
                    print(f"    오류: {e}")

            elif verb == "select" and len(parts) >= 3:
                css = parts[1]
                text = parts[2]
                try:
                    Select(driver.find_element(By.CSS_SELECTOR, css)).select_by_visible_text(text)
                    actions.append({"type": "select", "css": css, "text": text, "delay": 0.3, "_설명": f"{css}에서 '{text}' 선택"})
                except Exception as e:
                    print(f"    오류: {e}")

            elif verb == "wait":
                sec = float(parts[1]) if len(parts) >= 2 else 1
                time.sleep(sec)
                actions.append({"type": "wait", "seconds": sec, "_설명": f"{sec}초 대기"})

            elif verb == "screenshot":
                LOG_DIR.mkdir(exist_ok=True)
                fn = f"rec_{datetime.now().strftime('%H%M%S')}.png"
                driver.save_screenshot(str(LOG_DIR / fn))
                actions.append({"type": "screenshot", "filename": fn, "_설명": "스크린샷"})

            elif verb == "scroll":
                px = int(parts[1]) if len(parts) >= 2 else 300
                driver.execute_script(f"window.scrollBy(0, {px})")
                actions.append({"type": "scroll", "amount": px, "_설명": f"스크롤 {px}px"})

            else:
                print("    알 수 없는 명령입니다.")
                print(commands_help)

    finally:
        driver.quit()

    # 저장
    macro = {
        "name": Path(output).stem,
        "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actions": actions
    }

    with open(output, "w", encoding="utf-8") as f:
        json.dump(macro, f, ensure_ascii=False, indent=2)

    print(f"\n매크로 저장 → {output} ({len(actions)}개 액션)")


# ── 샘플 ──────────────────────────────────────────────

def create_sample():
    """샘플 매크로 생성"""
    sample = {
        "name": "사내시스템_일일조회",
        "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "description": "사내 시스템 접속 → 일일 보고서 조회 → 다운로드 예시",
        "actions": [
            {"type": "navigate", "url": "https://example.com/login", "delay": 1, "_설명": "로그인 페이지 이동"},
            {"type": "type", "id": "username", "text": "my_id", "delay": 0.3, "_설명": "아이디 입력"},
            {"type": "type", "id": "password", "text": "${PASSWORD}", "delay": 0.3, "_설명": "비밀번호 입력 (환경변수)"},
            {"type": "click", "css": "button[type=submit]", "delay": 2, "_설명": "로그인 버튼 클릭"},
            {"type": "wait_for", "css": ".dashboard", "timeout": 10, "_설명": "대시보드 로딩 대기"},
            {"type": "navigate", "url": "https://example.com/reports/daily", "delay": 2, "_설명": "보고서 페이지 이동"},
            {"type": "select", "css": "#report-type", "text": "일일 현황", "delay": 0.5, "_설명": "보고서 유형 선택"},
            {"type": "click", "css": "#btn-search", "delay": 3, "_설명": "조회 버튼 클릭"},
            {"type": "wait_for", "css": ".report-table", "timeout": 15, "_설명": "결과 테이블 대기"},
            {"type": "screenshot", "filename": "report_result.png", "_설명": "결과 스크린샷"},
            {"type": "click", "css": "#btn-download", "delay": 1, "_설명": "다운로드 버튼"},
            {"type": "download_wait", "timeout": 30, "_설명": "다운로드 완료 대기"},
        ]
    }

    output = Path(__file__).parent / "sample_macro.json"
    with open(output, "w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False, indent=2)

    print(f"샘플 매크로 생성 → {output}")
    print("이 파일의 URL과 셀렉터를 수정한 뒤 play로 실행하세요.")


def validate_macro(macro_path: str):
    """매크로 JSON 검증"""
    try:
        with open(macro_path, "r", encoding="utf-8") as f:
            macro = json.load(f)
    except json.JSONDecodeError as e:
        print(f"[오류] JSON 파싱 실패: {e}")
        return

    actions = macro.get("actions", [])
    print(f"매크로: {macro.get('name', '?')}")
    print(f"액션 수: {len(actions)}")
    print()

    errors = 0
    for i, action in enumerate(actions):
        issues = []
        if "type" not in action:
            issues.append("type 누락")

        atype = action.get("type", "")
        if atype in ["click", "type", "select", "wait_for", "wait_clickable"]:
            has_selector = any(k in action for k in ["css", "xpath", "id", "name", "class", "selector"])
            if not has_selector:
                issues.append("셀렉터 누락")

        if atype == "type" and "text" not in action:
            issues.append("text 누락")
        if atype == "navigate" and "url" not in action:
            issues.append("url 누락")

        if issues:
            desc = action.get("_설명", atype)
            print(f"  [{i+1}] {desc}: {', '.join(issues)}")
            errors += 1

    if errors == 0:
        print("  모든 액션이 유효합니다.")
    else:
        print(f"\n  {errors}개 문제 발견")


# ── 메인 ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="웹 반복 클릭 매크로 도구",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    # play
    p = sub.add_parser("play", help="매크로 실행")
    p.add_argument("macro", help="매크로 JSON 파일")
    p.add_argument("--headless", action="store_true", help="백그라운드 실행")
    p.add_argument("--download-dir", help="다운로드 경로")

    # record
    r = sub.add_parser("record", help="대화형 매크로 녹화")
    r.add_argument("-o", "--output", default="recorded_macro.json", help="저장 경로")

    # sample
    sub.add_parser("sample", help="샘플 매크로 생성")

    # validate
    v = sub.add_parser("validate", help="매크로 검증")
    v.add_argument("macro", help="매크로 JSON 파일")

    args = parser.parse_args()

    if args.command == "play":
        driver = create_driver(headless=args.headless, download_dir=args.download_dir)
        try:
            player = MacroPlayer(driver)
            player.play(args.macro)
        finally:
            input("\nEnter를 누르면 브라우저를 닫습니다...")
            driver.quit()

    elif args.command == "record":
        record_macro(args.output)

    elif args.command == "sample":
        create_sample()

    elif args.command == "validate":
        validate_macro(args.macro)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
