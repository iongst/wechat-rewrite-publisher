import pytest
from app.services.scraper.wechat import WechatScraper


def test_can_handle():
    scraper = WechatScraper()
    assert scraper.can_handle("https://mp.weixin.qq.com/s/abc123")
    assert not scraper.can_handle("https://zhihu.com/article/123")


@pytest.mark.asyncio
async def test_scrape_invalid_url():
    scraper = WechatScraper()
    with pytest.raises(Exception):
        await scraper.scrape("https://mp.weixin.qq.com/s/invalid_test_url")
