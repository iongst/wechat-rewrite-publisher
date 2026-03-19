"""
微信公众号发布器 - 使用 wechatpy 库
需要配置 WECHAT_APP_ID 和 WECHAT_APP_SECRET
"""
from typing import Optional
from app.config import settings
from app.core.exceptions import PublishError
from .base import BasePublisher, PublishResult


class WechatPublisher(BasePublisher):
    def platform_name(self) -> str:
        return "wechat"

    async def publish(
        self,
        title: str,
        content: str,
        cover_image: Optional[str] = None,
    ) -> PublishResult:
        if not settings.WECHAT_APP_ID or not settings.WECHAT_APP_SECRET:
            return PublishResult(
                success=False,
                error_msg="WECHAT_APP_ID / WECHAT_APP_SECRET 未配置",
            )
        try:
            # wechatpy 是同步库，用 asyncio.to_thread 包装
            import asyncio
            result = await asyncio.to_thread(self._sync_publish, title, content, cover_image)
            return result
        except Exception as e:
            return PublishResult(success=False, error_msg=str(e))

    def _sync_publish(
        self,
        title: str,
        content: str,
        cover_image: Optional[str],
    ) -> PublishResult:
        from wechatpy import WeChatClient
        from wechatpy.client.api import WeChatDraft

        client = WeChatClient(settings.WECHAT_APP_ID, settings.WECHAT_APP_SECRET)

        # 上传封面图片（若有）
        thumb_media_id = None
        if cover_image:
            try:
                import httpx
                img_bytes = httpx.get(cover_image, timeout=10).content
                resp = client.media.upload("thumb", ("cover.jpg", img_bytes, "image/jpeg"))
                thumb_media_id = resp.get("media_id")
            except Exception:
                pass

        article = {
            "title": title,
            "content": content,
            "thumb_media_id": thumb_media_id or "",
        }
        result = client.draft.add([article])
        media_id = result.get("media_id", "")
        return PublishResult(
            success=True,
            platform_id=media_id,
            response_data=result,
        )
