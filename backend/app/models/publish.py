from sqlalchemy import String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.database import Base


class PublishLog(Base):
    __tablename__ = "publish_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    rewrite_id: Mapped[int] = mapped_column(
        ForeignKey("rewrite_results.id"), index=True
    )
    platform: Mapped[str] = mapped_column(String(64))  # wechat | zhihu | toutiao | jianshu
    status: Mapped[str] = mapped_column(String(32), default="pending")
    # pending | publishing | success | failed
    platform_url: Mapped[str | None] = mapped_column(String(1024))
    platform_id: Mapped[str | None] = mapped_column(String(256))
    response_data: Mapped[dict | None] = mapped_column(JSON)
    error_msg: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    rewrite: Mapped["RewriteResult"] = relationship(back_populates="publish_logs")
