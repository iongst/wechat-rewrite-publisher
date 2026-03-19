from sqlalchemy import String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.database import Base


class RewriteResult(Base):
    __tablename__ = "rewrite_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True)
    title: Mapped[str | None] = mapped_column(String(512))
    content: Mapped[str | None] = mapped_column(Text)
    prompt_config: Mapped[dict | None] = mapped_column(JSON)  # 改写参数
    model_used: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    # pending | rewriting | done | failed
    error_msg: Mapped[str | None] = mapped_column(Text)
    meta_data: Mapped[dict | None] = mapped_column(JSON)  # image_mapping, missing_placeholders
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    article: Mapped["Article"] = relationship(back_populates="rewrites")
    publish_logs: Mapped[list["PublishLog"]] = relationship(
        back_populates="rewrite", cascade="all, delete-orphan"
    )
