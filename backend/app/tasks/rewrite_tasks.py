import asyncio
from sqlalchemy import select

from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models import Article, RewriteResult
from app.models.processed import ProcessedArticle
from app.services.rewriter import OpenAIRewriter
from app.services.rewriter.base import RewriteConfig
from app.services.rewriter.openai_rewriter import blocks_to_llm_text, check_missing_placeholders


@celery_app.task(bind=True, name="tasks.rewrite_article")
def rewrite_article_task(self, rewrite_id: int):
    asyncio.run(_rewrite(rewrite_id))


async def _rewrite(rewrite_id: int):
    async with AsyncSessionLocal() as db:
        rewrite = await db.get(RewriteResult, rewrite_id)
        if not rewrite:
            return

        article = await db.get(Article, rewrite.article_id)
        if not article:
            return

        rewrite.status = "rewriting"
        await db.commit()

        config_data = rewrite.prompt_config or {}
        config = RewriteConfig(
            tone=config_data.get("tone", "professional"),
            length=config_data.get("length", "same"),
            keep_structure=config_data.get("keep_structure", True),
            custom_prompt=config_data.get("custom_prompt"),
            context_description=config_data.get("context_description"),
        )

        # 优先使用规整后的 content_blocks，否则回退到原始文本
        stmt = select(ProcessedArticle).where(ProcessedArticle.article_id == article.id)
        processed = (await db.execute(stmt)).scalar_one_or_none()

        image_mapping: dict = {}
        if processed and processed.content_blocks:
            llm_text, image_mapping = blocks_to_llm_text(processed.content_blocks)
        else:
            llm_text = article.content_text or ""

        rewriter = OpenAIRewriter()
        try:
            result = await rewriter.rewrite(article.title, llm_text, config)
            missing = check_missing_placeholders(result.content, image_mapping)
            rewrite.title = result.title
            rewrite.content = result.content
            rewrite.model_used = result.model_used
            rewrite.status = "done"
            rewrite.meta_data = {
                "image_mapping": image_mapping,
                "missing_placeholders": missing,
            }
        except Exception as e:
            rewrite.status = "failed"
            rewrite.error_msg = str(e)

        await db.commit()
