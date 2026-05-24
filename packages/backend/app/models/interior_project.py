from datetime import datetime

from sqlalchemy import String, Float, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class InteriorProject(Base):
    __tablename__ = "interior_projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    # 시공 정보
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    area_pyeong: Mapped[float | None] = mapped_column(Float)
    style: Mapped[str | None] = mapped_column(String(50))
    region: Mapped[str | None] = mapped_column(String(100))
    building_type: Mapped[str | None] = mapped_column(String(50))
    duration_days: Mapped[int | None] = mapped_column(Integer)
    budget_range: Mapped[str | None] = mapped_column(String(50))
    description: Mapped[str | None] = mapped_column(Text)

    # 상태
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # relationships
    user = relationship("User")
    photos = relationship("ProjectPhoto", back_populates="project", cascade="all, delete-orphan")
    contents = relationship("GeneratedContent", back_populates="project", cascade="all, delete-orphan")
    portfolio = relationship("Portfolio", back_populates="project", uselist=False, cascade="all, delete-orphan")
