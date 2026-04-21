"""新闻爬虫模块 - 东方财富"""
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


async def fetch(url: str, timeout: int = 60) -> str:
    """使用 Playwright 获取页面"""
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=False)
        page = await browser.new_page()
        await page.goto(url)
        await page.wait_for_timeout(5000)  # 等待页面加载完成
        return await page.inner_text("body")  # 获取页面文本内容


async def fetch_all(urls: List[tuple]) -> List[NewsItem]:
    """并行爬取多个URL"""
    async def fetch_one(name: str, url: str) -> NewsItem:
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="chrome", headless=False)
            page = await browser.new_page()
            await page.goto(url)
            await page.wait_for_timeout(5000)
            html = await page.inner_text("body")
            return NewsItem(
                title=name,
                content=html,
                source=name,
                url=url
            )
    
    tasks = [fetch_one(name, url) for name, url in urls]
    return await asyncio.gather(*tasks)


def crawl() -> List[NewsItem]:
    """爬取新闻（并行）"""
    urls = [
        ("东方财富", "https://www.eastmoney.com/default.html"),
        ("微博热搜", "https://s.weibo.com/top/summary?cate=realtimehot"),
        ("百度热搜", "https://www.baidu.com/"),
    ]
    
    logger.info(f"开始并行爬取 {len(urls)} 个来源...")
    res = asyncio.run(fetch_all(urls))
    logger.info(f"并行爬取完成，获取 {len(res)} 条新闻")
    return list(res)