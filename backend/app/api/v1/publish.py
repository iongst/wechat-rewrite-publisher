from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import RewriteResult, PublishLog
from app.schemas import PublishCreate, PublishOut
from app.core.exceptions import NotFoundError
from app.tasks.publish_tasks import publish_article_task

router = APIRouter(prefix="/publish", tags=["publish"])

SUPPORTED_PLATFORMS = ["wechat", "zhihu", "toutiao", "jianshu"]


@router.post("", response_model=list[PublishOut], status_code=201)
async def publish(payload: PublishCreate, db: AsyncSession = Depends(get_db)):
    """发布改写内容到多个平台"""
    rewrite = await db.get(RewriteResult, payload.rewrite_id)
    if not rewrite:
        raise NotFoundError("RewriteResult", payload.rewrite_id)

    logs = []
    for platform in payload.platforms:
        log = PublishLog(rewrite_id=payload.rewrite_id, platform=platform, status="pending")
        db.add(log)
        await db.flush()
        await db.refresh(log)
        publish_article_task.delay(log.id)
        logs.append(log)
    return logs


@router.get("", response_model=list[PublishOut])
async def list_publish_logs(rewrite_id: int, db: AsyncSession = Depends(get_db)):
    rows = await db.scalars(
        select(PublishLog)
        .where(PublishLog.rewrite_id == rewrite_id)
        .order_by(PublishLog.created_at.desc())
    )
    return list(rows)


@router.get("/platforms", response_model=list[str])
async def list_platforms():
    return SUPPORTED_PLATFORMS
