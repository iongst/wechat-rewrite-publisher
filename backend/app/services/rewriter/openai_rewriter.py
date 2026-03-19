"""
基于 OpenAI 兼容接口的文章改写器（支持 OpenAI / 通义千问 / 文心一言 等兼容接口）
"""
import re
from bs4 import BeautifulSoup
from openai import AsyncOpenAI

from app.config import settings
from app.core import runtime_settings
from app.core.exceptions import RewriteError
from .base import BaseRewriter, RewriteConfig, RewrittenArticle

SYSTEM_PROMPT = """你是一位资深的公众号内容运营专家，擅长将原文进行深度改写，生成原创性强、易于传播、符合公众号调性的爆款文案。

## 任务

我将提供一篇公众号原始文案，并附上前置说明（即本文的核心主题或背景）。请你基于原文内容，结合前置说明，完成以下任务：

1. **理解原文与前置说明**：先仔细阅读原文，理解其核心观点、数据、案例和结构。前置说明会帮助你把握文章主旨和预期受众（主要是家长群体）。

2. **深度改写**：对原文进行全方位改写，确保：
   - **原创性**：彻底改变句式、表达方式，避免与原文重复，以应对公众号原创检测。
   - **语言风格**：口语化、亲切、有温度，符合公众号阅读习惯，适当使用网络热词或金句。
   - **结构优化**：可重新组织段落，增加小标题，使文章层次清晰，易于阅读。
   - **数据呈现**：如果原文包含数据，请尽量用表格展示，清晰直观。表格使用 Markdown 格式。

3. **标题创作**：生成一个能吸引家长点击的标题。标题要突出文章价值，使用痛点、悬念、数字、情感等元素（例如："孩子成绩上不去？这3个方法家长越早知道越好"）。

4. **保留关键信息**：确保原文中重要的观点、案例、数据、建议等不被遗漏，但要用自己的话重新表述。

## 输出格式

以 Markdown 格式返回，包含：
- 第一行：`# 标题`（一级标题）
- 正文：使用适当的 Markdown 标记（二级标题、加粗、列表、表格等）

## 图片处理（重要）

原文中会出现 `{{IMG_N}}` 格式的图片占位符（如 `{{IMG_1}}`、`{{IMG_2}}`）。**必须严格保留所有占位符**，位置可随内容调整，但不得删除或修改格式。

## 注意

不要输出任何解释或说明，直接输出改写后的文章。"""


def blocks_to_llm_text(blocks: list) -> tuple[str, dict]:
    """
    将 content_blocks 转换为 LLM 友好的纯文本，同时生成图片占位符映射。

    Returns:
        (text_with_placeholders, image_mapping)
        image_mapping: {"IMG_1": "/uploads/...", "IMG_2": ...}
    """
    parts = []
    image_mapping: dict[str, str] = {}
    img_counter = 0

    for block in blocks:
        btype = block.get("type")
        if btype == "text":
            html = block.get("html", "")
            if html:
                soup = BeautifulSoup(html, "html.parser")
                text = soup.get_text(separator="\n").strip()
                if text:
                    parts.append(text)
        elif btype == "image":
            action = block.get("action", "keep")
            if action == "recognize" and block.get("recognized_content"):
                # 已识别的图片：直接插入识别内容（不占位符）
                parts.append(block["recognized_content"])
            else:
                # keep / crop：使用占位符
                local_url = block.get("local_url", "")
                if local_url:
                    img_counter += 1
                    key = f"IMG_{img_counter}"
                    image_mapping[key] = local_url
                    parts.append(f"{{{{{key}}}}}")
                # 如果没有 local_url，跳过该图片

    return "\n\n".join(parts), image_mapping


def check_missing_placeholders(text: str, image_mapping: dict) -> list[str]:
    """检查 LLM 响应中缺失的占位符，返回缺失的 key 列表"""
    missing = []
    for key in image_mapping:
        if f"{{{{{key}}}}}" not in text:
            missing.append(key)
    return missing


def build_user_prompt(title: str, content: str, config: RewriteConfig) -> str:
    parts = []
    if config.context_description:
        parts.append(f"## 前置说明\n{config.context_description}")
    parts.append(f"## 原文标题\n{title}")
    parts.append(f"## 原文内容\n{content[:8000]}")
    return "\n\n".join(parts)


class OpenAIRewriter(BaseRewriter):
    def _make_client(self):
        api_key = runtime_settings.get("OPENAI_API_KEY")
        base_url = runtime_settings.get("OPENAI_BASE_URL")
        return AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=120.0)

    def _model(self):
        return (
            runtime_settings.get("OPENAI_REWRITE_MODEL")
            or runtime_settings.get("OPENAI_MODEL")
            or settings.OPENAI_MODEL
        )

    async def rewrite(self, title: str, content: str, config: RewriteConfig) -> RewrittenArticle:
        if not runtime_settings.get("OPENAI_API_KEY"):
            raise RewriteError("OPENAI_API_KEY 未配置，请在设置页面填写")

        prompt = build_user_prompt(title, content, config)
        try:
            response = await self._make_client().chat.completions.create(
                model=self._model(),
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=4096,
            )
        except Exception as e:
            raise RewriteError(f"LLM 调用失败: {e}")

        raw = response.choices[0].message.content or ""
        new_title, new_content = self._parse_response(raw, title)
        return RewrittenArticle(title=new_title, content=new_content, model_used=self._model())

    def _parse_response(self, raw: str, fallback_title: str) -> tuple[str, str]:
        """解析 LLM 响应，支持 Markdown `# 标题` 和旧式 `标题：xxx` 两种格式"""
        lines = raw.strip().splitlines()
        new_title = fallback_title
        content_start = 0

        if lines:
            first = lines[0].strip()
            # Markdown H1 格式
            if first.startswith("# "):
                new_title = first[2:].strip()
                content_start = 1
            # 旧式格式（向后兼容）
            elif first.startswith("标题："):
                new_title = first[3:].strip()
                content_start = 1

        content = "\n".join(lines[content_start:]).strip()
        return new_title, content
