from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import User, Tool, UsageLog
from app.schemas.auth import UserResponse
from app.schemas.tool import ToolResponse
from app.dependencies import require_admin
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/users", response_model=list[UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return db.query(User).offset(skip).limit(limit).all()


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    role: str | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise NotFoundError("사용자를 찾을 수 없습니다")

    if role is not None:
        user.role = role
    if is_active is not None:
        user.is_active = is_active

    db.commit()
    db.refresh(user)
    return user


@router.get("/tools", response_model=list[ToolResponse])
def list_all_tools(db: Session = Depends(get_db)):
    return db.query(Tool).order_by(Tool.display_order).all()


@router.put("/tools/{tool_id}", response_model=ToolResponse)
def update_tool(
    tool_id: int,
    is_enabled: bool | None = None,
    display_order: int | None = None,
    db: Session = Depends(get_db),
):
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise NotFoundError("도구를 찾을 수 없습니다")

    if is_enabled is not None:
        tool.is_enabled = is_enabled
    if display_order is not None:
        tool.display_order = display_order

    db.commit()
    db.refresh(tool)
    return tool


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar()
    active_users = db.query(func.count(User.id)).filter(User.is_active).scalar()
    total_usage = db.query(func.count(UsageLog.id)).scalar()

    # 도구별 사용량
    tool_stats = (
        db.query(Tool.name, func.count(UsageLog.id))
        .join(UsageLog, UsageLog.tool_id == Tool.id)
        .group_by(Tool.name)
        .all()
    )

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_usage": total_usage,
        "tool_usage": {name: count for name, count in tool_stats},
    }
