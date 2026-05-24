from datetime import datetime

from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ProjectPhoto(Base):
    __tablename__ = "project_photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("interior_projects.id"), nullable=False, index=True)

    # 파일 정보
    s3_key_original: Mapped[str] = mapped_column(String(500), nullable=False)
    s3_key_enhanced: Mapped[str | None] = mapped_column(String(500))
    s3_key_thumbnail: Mapped[str | None] = mapped_column(String(500))
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)

    # 메타데이터
    photo_type: Mapped[str] = mapped_column(String(20), nullable=False)  # before, after, progress
    room_type: Mapped[str | None] = mapped_column(String(50))  # 거실, 주방, 침실, 화장실 등
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    caption: Mapped[str | None] = mapped_column(String(200))

    # 보정 상태
    enhancement_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    enhancement_params: Mapped[str | None] = mapped_column(Text)  # JSON

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    project = relationship("InteriorProject", back_populates="photos")
