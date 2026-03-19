from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, RewriteResult
from app.schemas import RewriteCreate, RewriteOut, RewriteUpdate
from app.core.exceptions import NotFoundError
from app.tasks.rewrite_tasks import rewrite_article_task

router = APIRouter(prefix="/rewrites", tags=["rewrites"])


@router.post("", response_model=RewriteOut, status_code=201)
async def create_rewrite(payload: RewriteCreate, db: AsyncSession = Depends(get_db)):
    """为已抓取文章创建改写任务"""
    article = await db.get(Article, payload.article_id)
    if not article:
        raise NotFoundError("Article", payload.article_id)

    rewrite = RewriteResult(
        article_id=payload.article_id,
        prompt_config=payload.config.model_dump(),
        status="pending",
    )
    db.add(rewrite)
    await db.flush()
    await db.refresh(rewrite)

    rewrite_article_task.delay(rewrite.id)
    return rewrite


@router.get("", response_model=list[RewriteOut])
async def list_rewrites(article_id: int, db: AsyncSession = Depends(get_db)):
    rows = await db.scalars(
        select(RewriteResult)
        .where(RewriteResult.article_id == article_id)
        .order_by(RewriteResult.created_at.desc())
    )
    return list(rows)


@router.get("/{rewrite_id}", response_model=RewriteOut)
async def get_rewrite(rewrite_id: int, db: AsyncSession = Depends(get_db)):
    rewrite = await db.get(RewriteResult, rewrite_id)
    if not rewrite:
        raise NotFoundError("RewriteResult", rewrite_id)
    return rewrite


@router.patch("/{rewrite_id}", response_model=RewriteOut)
async def update_rewrite(
    rewrite_id: int, payload: RewriteUpdate, db: AsyncSession = Depends(get_db)
):
    """人工编辑改写结果"""
    rewrite = await db.get(RewriteResult, rewrite_id)
    if not rewrite:
        raise NotFoundError("RewriteResult", rewrite_id)
    if payload.title is not None:
        rewrite.title = payload.title
    if payload.content is not None:
        rewrite.content = payload.content
    return rewrite
