"""초기 도구 데이터 시드"""
from sqlalchemy.orm import Session
from app.models.tool import Tool

TOOLS_SEED = [
    {"code": "pdf_toolkit", "name": "PDF 일괄 처리", "description": "PDF 합치기/분리/워터마크/페이지 추출", "category": "server", "icon": "FilePdfOutlined", "display_order": 1},
    {"code": "file_version", "name": "파일 버전 해결", "description": "유사 파일 그룹핑 + 최신본 식별", "category": "server", "icon": "CopyOutlined", "display_order": 2},
    {"code": "multi_sender", "name": "멀티채널 발송", "description": "이메일 + 슬랙 동시 발송", "category": "server", "icon": "SendOutlined", "display_order": 3},
    {"code": "receipt_matcher", "name": "영수증 자동 매칭", "description": "법인카드 내역 ↔ 영수증 OCR 매칭", "category": "server", "icon": "AuditOutlined", "display_order": 4},
    {"code": "meeting_finder", "name": "회의 시간 탐색", "description": "참석자 공통 빈 시간 자동 탐색", "category": "server", "icon": "CalendarOutlined", "display_order": 5},
    {"code": "web_macro", "name": "웹 반복 매크로", "description": "브라우저 자동화 매크로 실행", "category": "server", "icon": "RobotOutlined", "display_order": 6},
    {"code": "screenshot_evidence", "name": "스크린샷 증빙", "description": "단축키 캡쳐 + Word 내보내기", "category": "local", "icon": "CameraOutlined", "display_order": 7},
    {"code": "copy_paste_rpa", "name": "복붙 자동화", "description": "경량 RPA 매크로 녹화/재생", "category": "local", "icon": "CopyOutlined", "display_order": 8},
    {"code": "morning_routine", "name": "출근 루틴 세팅", "description": "프로그램/웹/폴더 원클릭 실행", "category": "local", "icon": "CoffeeOutlined", "display_order": 9},
    {"code": "auto_away", "name": "자리비움 감지", "description": "PC 비활동 감지 → 상태 자동 변경", "category": "local", "icon": "UserSwitchOutlined", "display_order": 10},
]


def seed_tools(db: Session):
    existing = {t.code for t in db.query(Tool.code).all()}
    for data in TOOLS_SEED:
        if data["code"] not in existing:
            db.add(Tool(**data))
    db.commit()
