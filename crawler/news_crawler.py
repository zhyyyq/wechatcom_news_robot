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


def crawl() -> List[NewsItem]:
    """爬取新闻"""
    res = []

    logger.info("开始爬取东方财富...")
    html = asyncio.run(fetch("https://www.eastmoney.com/default.html"))
    logger.info("获取成功")
    logger.info("解析内容" + html[:100] + "...")
    res.append(NewsItem(
        title="东方财富首页内容",
        content=html,
        source="东方财富",
        url="https://www.eastmoney.com/default.html"
    ))

    logger.info("开始爬微博热搜...")
    html = asyncio.run(fetch("https://s.weibo.com/top/summary?cate=realtimehot"))
    logger.info("获取成功")
    logger.info("解析内容" + html[:100] + "...")
    res.append(NewsItem(
        title="微博热搜",
        content=html,
        source="微博热搜",
        url="https://s.weibo.com/top/summary?cate=realtimehot"
    ))

    logger.info("开始爬百度热搜...")
    html = asyncio.run(fetch("https://www.baidu.com/"))
    logger.info("获取成功")
    logger.info("解析内容" + html[:100] + "...")
    res.append(NewsItem(
        title="百度热搜",
        content=html,
        source="百度热搜",
        url="https://www.baidu.com/"
    ))

    return res