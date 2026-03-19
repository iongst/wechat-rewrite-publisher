import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from bs4 import BeautifulSoup

from app.database import get_db
from app.models import Article
from app.core.exceptions import NotFoundError
from app.services.image_service import download_image, save_base64_image, recognize_image

router = APIRouter(tags=["images"])


# ── Content Block Parser ──────────────────────────────────────────

def parse_html_to_blocks(html: str) -> list[dict]:
    """将文章 HTML 按 <img> 标签拆分为文字块和图片块交替排列"""
    img_re = re.compile(r'(<img\b[^>]*>)', re.IGNORECASE | re.DOTALL)
    parts = img_re.split(html)

    blocks = []
    block_id = 0

    for i, part in enumerate(parts):
        if img_re.fullmatch(part.strip()):
            # 图片块
            img_soup = BeautifulSoup(part, "html.parser")
            img = img_soup.find("img")
            if img:
                src = img.get("src", "")
                blocks.append({
                    "id": f"img_{block_id}",
                    "type": "image",
                    "url": src,
                    "local_url": None,
                    "action": None,
                    "recognized_content": None,
                    "recognized_type": None,
                })
                block_id += 1
        else:
            # 文字块，过滤空内容
            text = BeautifulSoup(part, "html.parser").get_text(strip=True)
            if text:
                blocks.append({
                    "id": f"text_{block_id}",
                    "type": "text",
                    "content": part,
                })
                block_id += 1

    return blocks


@router.get("/articles/{article_id}/blocks")
async def get_article_blocks(article_id: int, db: AsyncSession = Depends(get_db)):
    """将文章 HTML 解析为 content_blocks 返回（不写库）"""
    article = await db.get(Article, article_id)
    if not article:
        raise NotFoundError("Article", article_id)
    if not article.content_html:
        raise HTTPException(status_code=400, detail="文章内容尚未抓取")
    return parse_html_to_blocks(article.content_html)


# ── Image Operation Endpoints ─────────────────────────────────────

class KeepRequest(BaseModel):
    url: str
    article_id: int


class CropRequest(BaseModel):
    data_url: str   # data:image/jpeg;base64,...
    article_id: int


class RecognizeRequest(BaseModel):
    local_url: str
    type: str       # "text" | "table"


@router.post("/images/keep")
async def keep_image(payload: KeepRequest):
    """下载原图到服务器本地"""
    try:
        local_url = await download_image(payload.url, payload.article_id)
        return {"local_url": local_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"下载失败: {e}")


@router.post("/images/crop")
async def crop_image(payload: CropRequest):
    """保存前端裁剪后的 base64 图片"""
    try:
        local_url = save_base64_image(payload.data_url, payload.article_id)
        return {"local_url": local_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存裁剪图片失败: {e}")


@router.post("/images/recognize")
async def recognize_image_endpoint(payload: RecognizeRequest):
    """调用 LLM 识别图片内容（文字或表格）"""
    if payload.type not in ("text", "table"):
        raise HTTPException(status_code=400, detail="type 必须为 text 或 table")
    try:
        content = await recognize_image(payload.local_url, payload.type)
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"识别失败: {e}")
