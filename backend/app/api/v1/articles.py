from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article
from app.schemas import ArticleCreate, ArticleOut, ArticleList
from app.core.exceptions import NotFoundError
from app.tasks.scrape_tasks import scrape_article_task

router = APIRouter(prefix="/articles", tags=["articles"])


@router.post("", response_model=ArticleOut, status_code=201)
async def create_article(payload: ArticleCreate, db: AsyncSession = Depends(get_db)):
    """提交文章链接并触发异步抓取"""
    # Deduplicate
    existing = await db.scalar(select(Article).where(Article.url == payload.url))
    if existing:
        return existing

    article = Article(url=payload.url, title="待抓取", status="pending")
    db.add(article)
    await db.flush()
    await db.refresh(article)

    # Dispatch Celery task
    scrape_article_task.delay(article.id)
    return article


@router.get("", response_model=ArticleList)
async def list_articles(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    total = await db.scalar(select(func.count()).select_from(Article))
    rows = await db.scalars(
        select(Article).order_by(Article.created_at.desc()).offset((page - 1) * size).limit(size)
    )
    return ArticleList(total=total or 0, items=list(rows))


@router.get("/{article_id}", response_model=ArticleOut)
async def get_article(article_id: int, db: AsyncSession = Depends(get_db)):
    article = await db.get(Article, article_id)
    if not article:
        raise NotFoundError("Article", article_id)
    return article


@router.delete("/{article_id}", status_code=204)
async def delete_article(article_id: int, db: AsyncSession = Depends(get_db)):
    article = await db.get(Article, article_id)
    if not article:
        raise NotFoundError("Article", article_id)
    await db.delete(article)
