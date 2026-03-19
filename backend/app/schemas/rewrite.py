from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class RewriteConfig(BaseModel):
    tone: str = "professional"  # professional | casual | humorous
    length: str = "same"  # shorter | same | longer
    keep_structure: bool = True
    custom_prompt: Optional[str] = None
    context_description: Optional[str] = None


class RewriteCreate(BaseModel):
    article_id: int
    config: RewriteConfig = RewriteConfig()


class RewriteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None


class RewriteOut(BaseModel):
    id: int
    article_id: int
    title: Optional[str] = None
    content: Optional[str] = None
    prompt_config: Optional[dict] = None
    model_used: Optional[str] = None
    status: str
    error_msg: Optional[str] = None
    meta_data: Optional[dict] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
