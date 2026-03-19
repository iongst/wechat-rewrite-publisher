"""
微信公众号文章抓取器
优先使用 requests + BeautifulSoup，如果检测到动态加载则切换到 Playwright。
"""
import re
import urllib.parse
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional

from app.core.exceptions import ScrapeError
from app.config import settings
from .base import BaseScraper, ScrapedArticle

WECHAT_DOMAIN = "mp.weixin.qq.com"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


class WechatScraper(BaseScraper):
    def can_handle(self, url: str) -> bool:
        return WECHAT_DOMAIN in url

    async def scrape(self, url: str) -> ScrapedArticle:
        # 直接用 Playwright，微信对普通 HTTP 请求有验证拦截
        return await self._scrape_with_playwright(url)

    async def _scrape_with_requests(self, url: str) -> ScrapedArticle:
        async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=30) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                raise ScrapeError(f"HTTP {resp.status_code}", url)
            return self._parse_html(url, resp.text)

    async def _scrape_with_playwright(self, url: str) -> ScrapedArticle:
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise ScrapeError("Playwright not installed. Run: playwright install chromium", url)

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS)
            context = await browser.new_context(
                user_agent=HEADERS["User-Agent"],
                viewport={"width": 390, "height": 844},
            )
            page = await context.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)
            html = await page.content()
            await browser.close()
        return self._parse_html(url, html)

    def _parse_html(self, url: str, html: str) -> ScrapedArticle:
        soup = BeautifulSoup(html, "html.parser")

        # Check for verification page
        BLOCKED_SIGNALS = [
            "请在微信客户端打开链接",
            "此内容因违规无法查看",
            "该内容已被发布者删除",
        ]
        if any(s in html for s in BLOCKED_SIGNALS):
            raise ScrapeError(next(s for s in BLOCKED_SIGNALS if s in html), url)

        title = self._extract_title(soup)
        author = self._extract_meta(soup, "author") or self._extract_author(soup)
        account_name = self._extract_account(soup)
        published_at = self._extract_publish_time(soup, html)
        cover_image = self._extract_cover(soup)
        content_html, content_text = self._extract_content(soup)

        return ScrapedArticle(
            url=url,
            title=title or "未知标题",
            author=author,
            account_name=account_name,
            published_at=published_at,
            cover_image=cover_image,
            content_html=content_html,
            content_text=content_text,
        )

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        for selector in ["#activity-name", "h1.rich_media_title", "h2.rich_media_title"]:
            el = soup.select_one(selector)
            if el:
                return el.get_text(strip=True)
        tag = soup.find("title")
        return tag.get_text(strip=True) if tag else None

    def _extract_meta(self, soup: BeautifulSoup, name: str) -> Optional[str]:
        tag = soup.find("meta", attrs={"name": name})
        return tag.get("content", "").strip() if tag else None

    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        for selector in ["#js_author_name", ".rich_media_meta_primary"]:
            el = soup.select_one(selector)
            if el:
                return el.get_text(strip=True)
        return None

    def _extract_account(self, soup: BeautifulSoup) -> Optional[str]:
        el = soup.select_one("#js_name")
        return el.get_text(strip=True) if el else None

    def _extract_publish_time(self, soup: BeautifulSoup, html: str) -> Optional[datetime]:
        # Try script var
        match = re.search(r'var\s+ct\s*=\s*"(\d+)"', html)
        if match:
            try:
                return datetime.fromtimestamp(int(match.group(1)))
            except Exception:
                pass
        # Try meta
        el = soup.select_one("#publish_time")
        if el:
            text = el.get_text(strip=True)
            for fmt in ["%Y-%m-%d", "%Y年%m月%d日"]:
                try:
                    return datetime.strptime(text, fmt)
                except Exception:
                    pass
        return None

    def _extract_cover(self, soup: BeautifulSoup) -> Optional[str]:
        meta = soup.find("meta", property="og:image")
        if meta:
            return meta.get("content")
        img = soup.select_one("#js_content img")
        if img:
            return img.get("data-src") or img.get("src")
        return None

    def _extract_content(self, soup: BeautifulSoup) -> tuple[Optional[str], Optional[str]]:
        content_div = soup.select_one("#js_content")
        if not content_div:
            return None, None

        # 将懒加载图片的 data-src 替换为代理 URL（绕过防盗链）
        for img in content_div.find_all("img"):
            real_src = img.get("data-src") or img.get("src")
            if real_src and "mmbiz.qpic.cn" in real_src:
                img["src"] = f"/api/v1/proxy/image?url={urllib.parse.quote(real_src)}"
            elif real_src:
                img["src"] = real_src
            # 清理占位属性
            for attr in ["data-src", "data-ratio", "data-w", "data-fail"]:
                img.attrs.pop(attr, None)

        html = str(content_div)
        text = content_div.get_text(separator="\n", strip=True)
        return html, text
