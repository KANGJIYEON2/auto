from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Tool, UsageLog
from app.schemas.tool import ToolResponse, UsageLogResponse
from app.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api", tags=["tools"])


@router.get("/tools", response_model=list[ToolResponse])
def list_tools(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Tool).filter(Tool.is_enabled).order_by(Tool.display_order).all()


@router.get("/tools/{code}", response_model=ToolResponse)
def get_tool(code: str, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    tool = db.query(Tool).filter(Tool.code == code, Tool.is_enabled).first()
    if not tool:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("도구를 찾을 수 없습니다")
    return tool


@router.get("/usage-logs", response_model=list[UsageLogResponse])
def list_my_usage_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    logs = (
        db.query(UsageLog)
        .filter(UsageLog.user_id == user.id)
        .order_by(UsageLog.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    result = []
    for log in logs:
        resp = UsageLogResponse.model_validate(log)
        if log.tool:
            resp.tool_code = log.tool.code
            resp.tool_name = log.tool.name
        result.append(resp)
    return result
