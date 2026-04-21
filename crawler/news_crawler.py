"""新闻爬虫模块"""
import asyncio
from dataclasses import dataclass
from typing import List
from config import config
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


async def fetch_all(sources: List[tuple], user_prompt: str = "", max_concurrency: int = 3) -> List[NewsItem]:
    """并行爬取多个来源（限制并发数）"""
    semaphore = asyncio.Semaphore(max_concurrency)

    async def fetch_one(name: str, url: str) -> NewsItem:
        async with semaphore:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(channel="chrome", headless=False)
                page = await browser.new_page()
                url = url.replace("queryContent", user_prompt) if "queryContent" in url else url
                await page.goto(url)
                html = await page.inner_text("body")
                logger.info(f"爬取完成: {name} ({url})")
                logger.info(f"内容预览: {html[:100]}...")
                return NewsItem(title=name, content=html, source=name, url=url)

    tasks = [fetch_one(name, url) for name, url in sources if url]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [r for r in results if isinstance(r, NewsItem)]


def crawl(user_prompt: str = "") -> List[NewsItem]:
    """爬取新闻（并行）"""
    sources = [(s.name, s.url) for s in config.news_sources if s.enabled]
    logger.info(f"开始并行爬取 {len(sources)} 个来源: {[s[0] for s in sources]}")
    res = asyncio.run(fetch_all(sources, user_prompt))
    logger.info(f"并行爬取完成，获取 {len(res)} 条新闻")
    return list(res)