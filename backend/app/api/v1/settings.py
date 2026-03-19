from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core import runtime_settings

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_MODEL: Optional[str] = None
    OPENAI_REWRITE_MODEL: Optional[str] = None


@router.get("")
async def get_settings():
    data = runtime_settings.get_all()
    # Mask API key for display
    key = data.get("OPENAI_API_KEY", "")
    if key:
        data["OPENAI_API_KEY_MASKED"] = key[:8] + "****" + key[-4:] if len(key) > 12 else "****"
    else:
        data["OPENAI_API_KEY_MASKED"] = ""
    return data


@router.put("")
async def update_settings(payload: SettingsUpdate):
    runtime_settings.update(payload.model_dump(exclude_none=True))
    return {"ok": True}


@router.post("/test")
async def test_connection():
    """发送一个最小请求验证 API Key 和 Base URL 是否有效"""
    from openai import AsyncOpenAI
    api_key = runtime_settings.get("OPENAI_API_KEY")
    base_url = runtime_settings.get("OPENAI_BASE_URL")
    model = runtime_settings.get("OPENAI_MODEL")
    if not api_key:
        raise HTTPException(status_code=400, detail="OPENAI_API_KEY 未配置")
    try:
        client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "hi"}],
            max_tokens=5,
        )
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
