from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article
from app.models.processed import ProcessedArticle
from app.schemas.processed import ProcessedArticleCreate, ProcessedArticleOut
from app.core.exceptions import NotFoundError

router = APIRouter(tags=["processed"])


@router.post("/articles/{article_id}/processed", response_model=ProcessedArticleOut, status_code=201)
async def save_processed(
    article_id: int,
    payload: ProcessedArticleCreate,
    db: AsyncSession = Depends(get_db),
):
    """保存规整后的 content_blocks（有则覆盖，无则新建）"""
    article = await db.get(Article, article_id)
    if not article:
        raise NotFoundError("Article", article_id)

    # 查找已有记录
    existing = await db.scalar(
        select(ProcessedArticle).where(ProcessedArticle.article_id == article_id)
    )
    if existing:
        existing.content_blocks = payload.content_blocks
        await db.flush()
        await db.refresh(existing)
        return existing

    record = ProcessedArticle(article_id=article_id, content_blocks=payload.content_blocks)
    db.add(record)
    await db.flush()
    await db.refresh(record)
    return record


@router.get("/articles/{article_id}/processed", response_model=ProcessedArticleOut)
async def get_processed(article_id: int, db: AsyncSession = Depends(get_db)):
    """获取文章的规整结果"""
    record = await db.scalar(
        select(ProcessedArticle).where(ProcessedArticle.article_id == article_id)
    )
    if not record:
        raise HTTPException(status_code=404, detail="尚未保存规整结果")
    return record
