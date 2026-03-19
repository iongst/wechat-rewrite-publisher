from .base import BasePublisher, PublishResult
from .wechat import WechatPublisher
from .zhihu import ZhihuPublisher

PUBLISHERS = {
    "wechat": WechatPublisher,
    "zhihu": ZhihuPublisher,
}


def get_publisher(platform: str) -> BasePublisher:
    cls = PUBLISHERS.get(platform)
    if not cls:
        raise ValueError(f"Unsupported platform: {platform}")
    return cls()


__all__ = ["get_publisher", "BasePublisher", "PublishResult"]
