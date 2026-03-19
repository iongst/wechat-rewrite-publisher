from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ScrapedArticle:
    url: str
    title: str
    author: Optional[str] = None
    account_name: Optional[str] = None
    published_at: Optional[datetime] = None
    cover_image: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    meta_data: Optional[dict] = None


class BaseScraper(ABC):
    @abstractmethod
    async def scrape(self, url: str) -> ScrapedArticle:
        pass

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        pass
