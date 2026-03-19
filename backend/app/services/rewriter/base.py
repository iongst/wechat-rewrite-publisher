from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class RewriteConfig:
    tone: str = "professional"       # professional | casual | humorous
    length: str = "same"             # shorter | same | longer
    keep_structure: bool = True
    custom_prompt: Optional[str] = None
    context_description: Optional[str] = None


@dataclass
class RewrittenArticle:
    title: str
    content: str
    model_used: str


class BaseRewriter(ABC):
    @abstractmethod
    async def rewrite(self, title: str, content: str, config: RewriteConfig) -> RewrittenArticle:
        pass
