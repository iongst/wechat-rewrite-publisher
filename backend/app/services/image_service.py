"""
图片下载、裁剪、识别服务
"""
import base64
import os
import uuid
from urllib.parse import urlparse, parse_qs

import httpx

from app.config import settings
from app.core import runtime_settings

UPLOAD_ROOT = "uploads"

WECHAT_HEADERS = {
    "Referer": "https://mp.weixin.qq.com/",
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    ),
}


def _extract_original_url(url: str) -> str:
    """从代理 URL 中提取原始 mmbiz 地址"""
    if "/api/v1/proxy/image" in url:
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        return params.get("url", [url])[0]
    return url


def _article_dir(article_id: int) -> str:
    path = os.path.join(UPLOAD_ROOT, "articles", str(article_id))
    os.makedirs(path, exist_ok=True)
    return path


def _ext_from_content_type(ct: str) -> str:
    if "png" in ct:
        return ".png"
    if "gif" in ct:
        return ".gif"
    if "webp" in ct:
        return ".webp"
    return ".jpg"


async def download_image(url: str, article_id: int) -> str:
    """
    下载图片到本地，返回可访问的 URL 路径（如 /uploads/articles/1/uuid.jpg）
    """
    original_url = _extract_original_url(url)
    async with httpx.AsyncClient(follow_redirects=True, timeout=20) as client:
        resp = await client.get(original_url, headers=WECHAT_HEADERS)
        resp.raise_for_status()

    ct = resp.headers.get("content-type", "image/jpeg")
    ext = _ext_from_content_type(ct)
    filename = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join(_article_dir(article_id), filename)

    with open(save_path, "wb") as f:
        f.write(resp.content)

    return f"/uploads/articles/{article_id}/{filename}"


def save_base64_image(data_url: str, article_id: int) -> str:
    """
    保存前端传来的 base64 图片（裁剪后），返回本地 URL
    data_url 格式: data:image/jpeg;base64,<base64data>
    """
    header, encoded = data_url.split(",", 1)
    # header like "data:image/jpeg;base64"
    mime = header.split(":")[1].split(";")[0]
    ext = _ext_from_content_type(mime)
    filename = f"{uuid.uuid4().hex}_crop{ext}"
    save_path = os.path.join(_article_dir(article_id), filename)

    img_bytes = base64.b64decode(encoded)
    with open(save_path, "wb") as f:
        f.write(img_bytes)

    return f"/uploads/articles/{article_id}/{filename}"


async def recognize_image(local_url: str, recognize_type: str) -> str:
    """
    调用 OpenAI vision API 识别图片内容
    local_url: /uploads/articles/1/uuid.jpg
    recognize_type: "text" | "table"
    """
    if not runtime_settings.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY 未配置，请在设置页面填写")

    # local_url -> file path
    file_path = local_url.lstrip("/")  # "uploads/articles/1/uuid.jpg"
    with open(file_path, "rb") as f:
        img_bytes = f.read()

    img_b64 = base64.b64encode(img_bytes).decode()
    ext = file_path.rsplit(".", 1)[-1].lower()
    media_type = {
        "png": "image/png", "gif": "image/gif", "webp": "image/webp"
    }.get(ext, "image/jpeg")

    if recognize_type == "table":
        prompt = """你是一个表格识别专家。请分析用户提供的图片，识别其中的表格，并输出为 Markdown 格式。具体要求如下：

1. **识别表格区域**：图片中可能包含多个表格或表格与其他内容混排，请只提取表格部分，忽略周围的文本或图形。
2. **准确提取结构**：
   - 正确识别行、列、表头（thead）和表体（tbody）。
   - 对于合并单元格（colspan/rowspan），请用 Markdown 的列合并（使用 `---` 中的空格表示）或行合并（较复杂，Markdown 原生不支持跨行合并，可用文字说明或尝试用 HTML 标签，但优先用简单方式处理，如拆分单元格并标记"合并"）。
   - 如果无法完美表示合并，请在表格下方添加注释说明。
3. **保留表头**：将表格的第一行或多行作为表头（用 `| --- |` 分隔）。
4. **对齐方式**：如果图片中表格有明确的列对齐（如左对齐、居中对齐），请在 Markdown 分隔行中用 `:---`（左对齐）、`:---:`（居中）、`---:`（右对齐）表示。
5. **内容处理**：
   - 提取每个单元格内的文字，保持原样。
   - 如果单元格内包含换行，请用 `<br>` 代替。
6. **输出格式**：
   - 只输出 Markdown 表格，不要添加任何额外文字。
   - 如果图片中有多个表格，请依次输出每个表格，表格之间空一行分隔。
7. **特殊情况**：
   - 如果表格不完整或模糊，请尽力推测，并在表格后添加注释"[注：部分内容模糊，已尽力还原]"。
   - 如果图片中无表格，请回复"未检测到表格"。"""
    else:
        prompt = """你是一个专业的 OCR 文本提取助手。请仔细分析用户提供的图片，完成以下任务：

1. **提取所有可见文字**：包括正文、标题、标注、页眉页脚等，不要遗漏。
2. **保持段落结构**：根据图片中的换行、缩进、空白区域等，合理分段，使输出文本的段落与图片中的自然段落一致。
3. **忽略非文字元素**：如图片中的图标、装饰线、二维码、纯图形等，无需描述或转义。
4. **处理特殊格式**：
   - 若文字包含列表（如项目符号），请保留列表符号（如"·"、"1."等）。
   - 若文字包含公式或特殊符号，请尽量用 Unicode 字符表示，或保留原样。
5. **语言保持**：图片中的文字可能是中文、英文或混合，请原样输出，不要翻译。
6. **输出纯文本**：直接返回提取出的文字，不要添加任何额外说明、注释或 Markdown 格式。"""

    from openai import AsyncOpenAI
    client = AsyncOpenAI(
        api_key=runtime_settings.get("OPENAI_API_KEY"),
        base_url=runtime_settings.get("OPENAI_BASE_URL"),
        timeout=60.0,
    )
    response = await client.chat.completions.create(
        model=runtime_settings.get("OPENAI_MODEL") or settings.OPENAI_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{media_type};base64,{img_b64}"},
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        max_tokens=2048,
    )
    return response.choices[0].message.content or ""
