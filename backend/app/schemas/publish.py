from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class PublishCreate(BaseModel):
    rewrite_id: int
    platforms: list[str]  # ["wechat", "zhihu", "toutiao"]


class PublishOut(BaseModel):
    id: int
    rewrite_id: int
    platform: str
    status: str
    platform_url: Optional[str] = None
    platform_id: Optional[str] = None
    error_msg: Optional[str] = None
    published_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}
