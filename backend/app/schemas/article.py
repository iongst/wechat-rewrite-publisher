from pydantic import BaseModel, HttpUrl
from datetime import datetime
from typing import Optional


class ArticleCreate(BaseModel):
    url: str


class ArticleOut(BaseModel):
    id: int
    url: str
    title: str
    author: Optional[str] = None
    account_name: Optional[str] = None
    published_at: Optional[datetime] = None
    cover_image: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    status: str
    error_msg: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ArticleList(BaseModel):
    total: int
    items: list[ArticleOut]
