from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class PublishResult:
    success: bool
    platform_id: Optional[str] = None
    platform_url: Optional[str] = None
    error_msg: Optional[str] = None
    response_data: Optional[dict] = None


class BasePublisher(ABC):
    @abstractmethod
    async def publish(self, title: str, content: str, cover_image: Optional[str] = None) -> PublishResult:
        pass

    @abstractmethod
    def platform_name(self) -> str:
        pass
