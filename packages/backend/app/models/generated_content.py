from datetime import datetime

from sqlalchemy import String, Boolean, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class GeneratedContent(Base):
    __tablename__ = "generated_contents"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("interior_projects.id"), nullable=False, index=True)

    # 콘텐츠
    content_type: Mapped[str] = mapped_column(String(20), nullable=False)  # blog, instagram
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body_html: Mapped[str] = mapped_column(Text, nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    seo_keywords: Mapped[str | None] = mapped_column(Text)  # JSON array

    # 생성 정보
    ai_model: Mapped[str] = mapped_column(String(50), nullable=False)
    generation_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    is_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("InteriorProject", back_populates="contents")
