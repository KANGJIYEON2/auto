import time
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.models.usage_log import UsageLog


@contextmanager
def track_usage(db: Session, user_id: int, tool_id: int, action: str, ip_address: str = None):
    """사용 이력 자동 추적 컨텍스트 매니저"""
    log = UsageLog(
        user_id=user_id,
        tool_id=tool_id,
        action=action,
        status="processing",
        ip_address=ip_address,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    start = time.time()
    try:
        yield log
        log.status = "success"
    except Exception as e:
        log.status = "failed"
        log.error_message = str(e)[:500]
        raise
    finally:
        log.duration_ms = int((time.time() - start) * 1000)
        db.commit()
