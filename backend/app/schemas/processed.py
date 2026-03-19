from pydantic import BaseModel
from datetime import datetime


class ProcessedArticleCreate(BaseModel):
    content_blocks: list[dict]


class ProcessedArticleOut(BaseModel):
    id: int
    article_id: int
    content_blocks: list[dict]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
