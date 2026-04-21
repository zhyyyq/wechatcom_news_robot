"""新闻爬虫模块"""
import asyncio
from dataclasses import dataclass
from typing import List

from utils.logger import logger


@dataclass
class NewsItem:
    """新闻条目"""
    title: str
    content: str
    source: str
    url: str
    publish_time: str = ""


class NewsSummarizer:
    """新闻格式化"""

    @staticmethod
    def format_news_for_ai(news_list: List[NewsItem]) -> str:
        if not news_list:
            return "今日暂无新闻更新。"
        return "\n".join([f"【{i}】{n.title}\n{n.content[:200]}" for i, n in enumerate(news_list, 1)])


async def fetch_all(sources: List[tuple]) -> List[NewsItem]:
    """并行爬取多个来源"""
    async def fetch_one(name: str, url: str) -> NewsItem:
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="chrome", headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)
            html = await page.inner_text("body")
            return NewsItem(title=name, content=html[:3000], source=name, url=url)
    
    tasks = [fetch_one(name, url) for name, url in sources if url]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, NewsItem)]


def crawl(sources: List[tuple] = None) -> List[NewsItem]:
    """爬取新闻（并行）"""
    if sources is None:
        from config import config
        sources = [(s.name, s.url) for s in config.news_sources if s.enabled]
    
    logger.info(f"开始并行爬取 {len(sources)} 个来源: {[s[0] for s in sources]}")
    res = asyncio.run(fetch_all(sources))
    logger.info(f"并行爬取完成，获取 {len(res)} 条新闻")
    return list(res)