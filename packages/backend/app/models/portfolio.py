from datetime import datetime

from sqlalchemy import String, Boolean, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Portfolio(Base):
    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("interior_projects.id"), unique=True, nullable=False)

    # 공개 설정
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 커스터마이징
    display_title: Mapped[str | None] = mapped_column(String(200))
    display_description: Mapped[str | None] = mapped_column(Text)
    cover_photo_id: Mapped[int | None] = mapped_column(ForeignKey("project_photos.id"))

    # 통계
    view_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("InteriorProject", back_populates="portfolio")
    cover_photo = relationship("ProjectPhoto", foreign_keys=[cover_photo_id])
