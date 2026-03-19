import asyncio
from datetime import datetime
from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models import RewriteResult, PublishLog
from app.services.publisher import get_publisher


@celery_app.task(bind=True, name="tasks.publish_article")
def publish_article_task(self, publish_log_id: int):
    asyncio.run(_publish(publish_log_id))


async def _publish(publish_log_id: int):
    async with AsyncSessionLocal() as db:
        log = await db.get(PublishLog, publish_log_id)
        if not log:
            return

        rewrite = await db.get(RewriteResult, log.rewrite_id)
        if not rewrite:
            return

        log.status = "publishing"
        await db.commit()

        try:
            publisher = get_publisher(log.platform)
            result = await publisher.publish(
                title=rewrite.title or "",
                content=rewrite.content or "",
            )
            if result.success:
                log.status = "success"
                log.platform_id = result.platform_id
                log.platform_url = result.platform_url
                log.response_data = result.response_data
                log.published_at = datetime.utcnow()
            else:
                log.status = "failed"
                log.error_msg = result.error_msg
        except Exception as e:
            log.status = "failed"
            log.error_msg = str(e)

        await db.commit()
