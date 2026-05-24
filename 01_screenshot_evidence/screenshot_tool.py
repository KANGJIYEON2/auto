"""
스크린샷 증빙 자동화 도구

사용법:
  python screenshot_tool.py

단축키:
  Ctrl+Shift+S  → 전체 화면 캡쳐
  Ctrl+Shift+A  → 영역 선택 캡쳐
  Ctrl+Shift+D  → 오늘 캡쳐한 것들 Word 문서로 내보내기
  Ctrl+Shift+Q  → 종료
"""

import os
import sys
import json
import time
import threading
import tkinter as tk
from tkinter import simpledialog, messagebox, filedialog
from datetime import datetime
from pathlib import Path

import mss
import mss.tools
from PIL import Image, ImageTk, ImageDraw, ImageFont
from pynput import keyboard
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


# ── 설정 ──────────────────────────────────────────────

CONFIG_FILE = Path(__file__).parent / "config.json"

DEFAULT_CONFIG = {
    "save_dir": str(Path.home() / "Desktop" / "증빙캡쳐"),
    "image_format": "png",
    "add_timestamp_overlay": True,
    "auto_open_folder": False,
}


def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        # 누락된 키 보완
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, v)
        return cfg
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


config = load_config()
save_config(config)  # 기본 설정 파일 생성


# ── 유틸 ──────────────────────────────────────────────

def get_save_dir():
    """오늘 날짜 하위 폴더 반환 (없으면 생성)"""
    today = datetime.now().strftime("%Y-%m-%d")
    d = Path(config["save_dir"]) / today
    d.mkdir(parents=True, exist_ok=True)
    return d


def generate_filename(title: str = "") -> str:
    ts = datetime.now().strftime("%H%M%S")
    safe_title = "".join(c for c in title if c not in r'\/:*?"<>|').strip()
    name = f"{ts}_{safe_title}" if safe_title else ts
    return f"{name}.{config['image_format']}"


def add_timestamp_to_image(img: Image.Image) -> Image.Image:
    """이미지 좌하단에 타임스탬프 오버레이"""
    if not config["add_timestamp_overlay"]:
        return img

    draw = ImageDraw.Draw(img)
    ts_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    font_size = max(16, img.width // 80)
    try:
        font = ImageFont.truetype("malgun.ttf", font_size)
    except OSError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), ts_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    margin = 10
    x = margin
    y = img.height - th - margin - 5

    # 반투명 배경
    overlay_box = (x - 5, y - 3, x + tw + 10, y + th + 8)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.rectangle(overlay_box, fill=(0, 0, 0, 140))

    if img.mode != "RGBA":
        img = img.convert("RGBA")
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    draw.text((x, y), ts_text, fill=(255, 255, 255, 255), font=font)
    return img.convert("RGB")


# ── 전체 화면 캡쳐 ────────────────────────────────────

def capture_fullscreen(title: str = "") -> Path:
    with mss.mss() as sct:
        monitor = sct.monitors[0]  # 전체 모니터
        raw = sct.grab(monitor)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    img = add_timestamp_to_image(img)
    save_path = get_save_dir() / generate_filename(title)
    img.save(str(save_path))
    return save_path


# ── 영역 선택 캡쳐 ────────────────────────────────────

class RegionSelector:
    """반투명 오버레이에서 드래그로 영역 선택"""

    def __init__(self, on_selected):
        self.on_selected = on_selected
        self.start_x = 0
        self.start_y = 0
        self.rect_id = None

        self.root = tk.Tk()
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-alpha", 0.3)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="black", cursor="cross")

        self.canvas = tk.Canvas(self.root, bg="black", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.root.bind("<Escape>", lambda e: self.cancel())

        self.root.mainloop()

    def on_press(self, event):
        self.start_x = event.x
        self.start_y = event.y

    def on_drag(self, event):
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, event.x, event.y,
            outline="red", width=2
        )

    def on_release(self, event):
        x1 = min(self.start_x, event.x)
        y1 = min(self.start_y, event.y)
        x2 = max(self.start_x, event.x)
        y2 = max(self.start_y, event.y)
        self.root.destroy()

        if abs(x2 - x1) > 10 and abs(y2 - y1) > 10:
            self.on_selected((x1, y1, x2, y2))

    def cancel(self):
        self.root.destroy()


def capture_region(title: str = "") -> Path | None:
    result = {}

    def on_selected(bbox):
        result["bbox"] = bbox

    RegionSelector(on_selected)

    if "bbox" not in result:
        return None

    x1, y1, x2, y2 = result["bbox"]

    with mss.mss() as sct:
        region = {"left": x1, "top": y1, "width": x2 - x1, "height": y2 - y1}
        raw = sct.grab(region)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    img = add_timestamp_to_image(img)
    save_path = get_save_dir() / generate_filename(title)
    img.save(str(save_path))
    return save_path


# ── Word 문서 내보내기 ────────────────────────────────

def export_to_word():
    """오늘 캡쳐 폴더의 이미지를 Word 문서로 내보내기"""
    save_dir = get_save_dir()
    images = sorted(save_dir.glob(f"*.{config['image_format']}"))

    if not images:
        show_notification("내보내기 실패", "오늘 캡쳐한 이미지가 없습니다.")
        return

    doc = Document()

    # 제목
    title_para = doc.add_heading("업무 증빙 스크린샷", level=1)
    date_para = doc.add_paragraph(f"작성일: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    date_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    doc.add_paragraph("")  # 빈 줄

    for i, img_path in enumerate(images, 1):
        # 파일명에서 제목 추출
        stem = img_path.stem
        parts = stem.split("_", 1)
        time_str = parts[0]
        img_title = parts[1] if len(parts) > 1 else ""

        # 시간 포맷팅
        if len(time_str) == 6:
            formatted_time = f"{time_str[:2]}:{time_str[2:4]}:{time_str[4:6]}"
        else:
            formatted_time = time_str

        # 소제목
        heading_text = f"{i}. [{formatted_time}]"
        if img_title:
            heading_text += f" {img_title}"
        doc.add_heading(heading_text, level=2)

        # 이미지 삽입 (폭 맞춤)
        doc.add_picture(str(img_path), width=Inches(6.0))
        last_paragraph = doc.paragraphs[-1]
        last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph("")  # 이미지 간 간격

    # 저장
    doc_name = f"증빙_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
    doc_path = save_dir / doc_name
    doc.save(str(doc_path))

    show_notification("Word 내보내기 완료", f"{len(images)}장 → {doc_name}")
    os.startfile(str(doc_path))


# ── 알림 ──────────────────────────────────────────────

def show_notification(title: str, message: str):
    """간단한 토스트 알림 (tkinter)"""
    def _show():
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)

        # 화면 우하단 배치
        w, h = 320, 80
        sx = root.winfo_screenwidth() - w - 20
        sy = root.winfo_screenheight() - h - 60
        root.geometry(f"{w}x{h}+{sx}+{sy}")

        root.configure(bg="#2d2d2d")

        tk.Label(
            root, text=title, font=("맑은 고딕", 11, "bold"),
            bg="#2d2d2d", fg="#4fc3f7", anchor="w"
        ).pack(fill=tk.X, padx=12, pady=(10, 0))

        tk.Label(
            root, text=message, font=("맑은 고딕", 9),
            bg="#2d2d2d", fg="white", anchor="w", wraplength=296
        ).pack(fill=tk.X, padx=12, pady=(2, 10))

        root.after(3000, root.destroy)
        root.mainloop()

    threading.Thread(target=_show, daemon=True).start()


# ── 제목 입력 다이얼로그 ──────────────────────────────

def ask_title() -> str:
    """캡쳐 제목 입력 (빈칸이면 제목 없이 저장)"""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    title = simpledialog.askstring(
        "캡쳐 제목",
        "증빙 제목을 입력하세요 (Enter로 건너뛰기):",
        parent=root
    )
    root.destroy()
    return title or ""


# ── 단축키 핸들러 ─────────────────────────────────────

class HotkeyHandler:
    def __init__(self):
        self.current_keys = set()
        self.running = True

    def on_press(self, key):
        self.current_keys.add(key)

        ctrl = (
            keyboard.Key.ctrl_l in self.current_keys
            or keyboard.Key.ctrl_r in self.current_keys
        )
        shift = (
            keyboard.Key.shift_l in self.current_keys
            or keyboard.Key.shift_r in self.current_keys
        )

        if ctrl and shift:
            try:
                char = key.char
            except AttributeError:
                char = None

            if char == "\x13":  # Ctrl+Shift+S
                threading.Thread(target=self.do_fullscreen, daemon=True).start()
            elif char == "\x01":  # Ctrl+Shift+A
                threading.Thread(target=self.do_region, daemon=True).start()
            elif char == "\x04":  # Ctrl+Shift+D
                threading.Thread(target=export_to_word, daemon=True).start()
            elif char == "\x11":  # Ctrl+Shift+Q
                self.running = False
                show_notification("종료", "스크린샷 도구를 종료합니다.")
                time.sleep(1)
                os._exit(0)

    def on_release(self, key):
        self.current_keys.discard(key)

    def do_fullscreen(self):
        title = ask_title()
        path = capture_fullscreen(title)
        show_notification("캡쳐 완료", f"저장: {path.name}")

    def do_region(self):
        title = ask_title()
        path = capture_region(title)
        if path:
            show_notification("영역 캡쳐 완료", f"저장: {path.name}")


# ── 메인 ──────────────────────────────────────────────

def main():
    print("=" * 50)
    print("  스크린샷 증빙 자동화 도구")
    print("=" * 50)
    print()
    print(f"  저장 위치: {config['save_dir']}")
    print()
    print("  단축키:")
    print("    Ctrl+Shift+S  → 전체 화면 캡쳐")
    print("    Ctrl+Shift+A  → 영역 선택 캡쳐")
    print("    Ctrl+Shift+D  → Word 문서로 내보내기")
    print("    Ctrl+Shift+Q  → 종료")
    print()
    print("  백그라운드에서 대기 중...")
    print()

    handler = HotkeyHandler()
    listener = keyboard.Listener(
        on_press=handler.on_press,
        on_release=handler.on_release
    )
    listener.start()

    try:
        while handler.running:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass

    listener.stop()
    print("종료되었습니다.")


if __name__ == "__main__":
    main()
