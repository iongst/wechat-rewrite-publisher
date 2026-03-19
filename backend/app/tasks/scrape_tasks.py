import asyncio
from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models import Article
from app.services.scraper import WechatScraper


@celery_app.task(bind=True, name="tasks.scrape_article")
def scrape_article_task(self, article_id: int):
    asyncio.run(_scrape(article_id))


async def _scrape(article_id: int):
    async with AsyncSessionLocal() as db:
        article = await db.get(Article, article_id)
        if not article:
            return

        article.status = "scraping"
        await db.commit()

        scraper = WechatScraper()
        try:
            result = await scraper.scrape(article.url)
            article.title = result.title
            article.author = result.author
            article.account_name = result.account_name
            article.published_at = result.published_at
            article.cover_image = result.cover_image
            article.content_html = result.content_html
            article.content_text = result.content_text
            article.status = "scraped"
        except Exception as e:
            article.status = "failed"
            article.error_msg = str(e)

        await db.commit()
