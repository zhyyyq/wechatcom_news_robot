"""新闻爬虫模块"""
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime
import time
import re
import asyncio

from utils.logger import logger


async def _fetch_with_playwright_impl(url: str, timeout: int = 30) -> Optional[str]:
    """Playwright 获取页面内容的内部实现"""
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
        page = await browser.new_page()
        
        try:
            await page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
            content = await page.content()
            return content
        except Exception as e:
            logger.warning(f"Playwright 获取页面失败: {url}, 错误: {e}")
            return None
        finally:
            await browser.close()


def fetch_with_playwright(url: str, timeout: int = 30) -> Optional[str]:
    """使用 Playwright 获取页面内容（同步封装）"""
    try:
        return asyncio.get_event_loop().run_until_complete(
            _fetch_with_playwright_impl(url, timeout)
        )
    except RuntimeError:
        return asyncio.run(_fetch_with_playwright_impl(url, timeout))


class EastMoneyPlaywrightCrawler:
    """东方财富网 Playwright 爬虫"""
    
    def __init__(self, timeout: int = 60):
        self.timeout = timeout
    
    def fetch(self) -> Optional[str]:
        """获取东方财富首页内容"""
        logger.info("使用 Playwright 获取东方财富首页...")
        content = fetch_with_playwright("https://www.eastmoney.com/default.html", self.timeout)
        if content:
            logger.info("Playwright 获取东方财富内容成功")
        return content
    
    def crawl(self) -> List[NewsItem]:
        """爬取东方财富新闻"""
        html = self.fetch()
        if not html:
            return []
        return self.parse(html)
    
    def parse(self, html: str) -> List[NewsItem]:
        """解析东方财富内容"""
        news_list = []
        news_list.append(NewsItem(
            title="东方财富首页内容",
            content=html[:8000],
            source="东方财富",
            url="https://www.eastmoney.com/default.html"
        ))
        return news_list


@dataclass
class NewsItem:
    """新闻条目"""
    title: str
    content: str
    source: str
    url: str
    publish_time: Optional[str] = None
    summary: Optional[str] = None


class NewsCrawler:
    """新闻爬虫"""
    
    def __init__(self, timeout: int = 30, retry_times: int = 3, user_agent: str = None):
        self.timeout = timeout
        self.retry_times = retry_times
        self.headers = {
            "User-Agent": user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        self.session = requests.Session()
    
    def fetch_page(self, url: str) -> Optional[str]:
        """获取页面内容"""
        for attempt in range(self.retry_times):
            try:
                response = self.session.get(
                    url,
                    headers=self.headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
                response.encoding = response.apparent_encoding or 'utf-8'
                return response.text
            except requests.RequestException as e:
                logger.warning(f"获取页面失败 (尝试 {attempt + 1}/{self.retry_times}): {url}, 错误: {e}")
                if attempt < self.retry_times - 1:
                    time.sleep(2 ** attempt)  # 指数退避
        return None
    
    def parse_36kr(self, html: str) -> List[NewsItem]:
        """解析36氪新闻"""
        news_list = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # 查找新闻条目
        articles = soup.select('div.article-item')
        if not articles:
            articles = soup.select('div.kr-shadow-content')
        
        for article in articles[:10]:  # 限制数量
            try:
                title_elem = article.select_one('a.news-title') or article.select_one('h3 a')
                content_elem = article.select_one('div.article-detail')
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '')
                    if link and not link.startswith('http'):
                        link = 'https://36kr.com' + link
                    
                    content = content_elem.get_text(strip=True)[:500] if content_elem else ""
                    
                    news_list.append(NewsItem(
                        title=title,
                        content=content,
                        source="36氪",
                        url=link
                    ))
            except Exception as e:
                logger.debug(f"解析36氪文章失败: {e}")
                continue
        
        return news_list
    
    def parse_zhihu(self, html: str) -> List[NewsItem]:
        """解析知乎热榜"""
        news_list = []
        soup = BeautifulSoup(html, 'html.parser')
        
        items = soup.select('div.List-item')[:10]
        
        for item in items:
            try:
                title_elem = item.select_one('h2') or item.select_one('span[data-za-extra-module]')
                content_elem = item.select_one('div.RichText')
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    content = content_elem.get_text(strip=True)[:500] if content_elem else ""
                    
                    news_list.append(NewsItem(
                        title=f"知乎: {title}",
                        content=content,
                        source="知乎",
                        url="https://www.zhihu.com/hot"
                    ))
            except Exception as e:
                logger.debug(f"解析知乎文章失败: {e}")
                continue
        
        return news_list
    
    def crawl_eastmoney(self) -> List[NewsItem]:
        """使用 Playwright 爬取东方财富"""
        playwright_crawler = EastMoneyPlaywrightCrawler(timeout=self.timeout)
        return playwright_crawler.crawl()
    
    def parse_eastmoney_raw(self, html: str) -> List[NewsItem]:
        """解析东方财富新闻 - 直接返回原始HTML供AI分析"""
        # 直接返回原始HTML内容，不做解析
        news_list = []
        news_list.append(NewsItem(
            title="东方财富首页内容",
            content=html[:8000],  # 限制内容长度
            source="东方财富",
            url="https://www.eastmoney.com/default.html"
        ))
        return news_list

    def parse_tenapi_news(self, html: str) -> List[NewsItem]:
        """解析tenapi.cn新闻API"""
        import json
        news_list = []
        
        try:
            data = json.loads(html)
            if data.get('code') != 200:
                logger.warning(f"API返回错误: {data.get('msg')}")
                return news_list
            
            items = data.get('data', {}).get('list', [])
            
            for i, item in enumerate(items[:10], 1):
                name = item.get('name', '')
                url = item.get('url', '')
                hotword = item.get('hotword', '')
                
                content = f"热度: {hotword}" if hotword else ""
                
                news_list.append(NewsItem(
                    title=f"【{i}】{name}",
                    content=content,
                    source="微博热搜" if 'hotword' in item else "头条新闻",
                    url=url
                ))
                
        except json.JSONDecodeError:
            logger.error("解析JSON失败")
        except Exception as e:
            logger.error(f"解析新闻失败: {e}")
        
        return news_list

    def parse_weibo_hot(self, html: str) -> List[NewsItem]:
        """解析微博热搜"""
        import json
        news_list = []
        
        try:
            data = json.loads(html)
            if data.get('ok') != 1:
                logger.warning("微博API返回错误")
                return news_list
            
            band_list = data.get('data', {}).get('band_list', [])
            
            for i, item in enumerate(band_list[:10], 1):
                word = item.get('word', '')
                num = item.get('num', 0)
                label_name = item.get('label_name', '')
                
                content = f"热度: {num}"
                if label_name:
                    content += f" | 标签: {label_name}"
                
                news_list.append(NewsItem(
                    title=f"【热搜{i}】{word}",
                    content=content,
                    source="微博热搜",
                    url=f"https://s.weibo.com/weibo?q={word}"
                ))
                
        except json.JSONDecodeError:
            logger.error("解析微博JSON失败")
        except Exception as e:
            logger.error(f"解析微博热搜失败: {e}")
        
        return news_list

    def parse_sina_news(self, html: str) -> List[NewsItem]:
        """解析新浪新闻API - 返回JSON格式"""
        import json
        news_list = []
        
        try:
            # 尝试解析JSON
            data = json.loads(html)
            items = data.get('result', {}).get('data', []) if isinstance(data, dict) else []
            
            for item in items[:10]:
                if isinstance(item, dict):
                    title = item.get('title', '')
                    content = item.get('intro', '') or item.get('ctime', '')
                    url = item.get('url', '')
                    source = item.get('media_name', '新浪新闻')
                    
                    news_list.append(NewsItem(
                        title=title,
                        content=f"{content} (来源: {source})",
                        source="新浪新闻",
                        url=url
                    ))
        except json.JSONDecodeError:
            # 如果不是JSON，尝试从HTML中提取新闻
            soup = BeautifulSoup(html, 'html.parser')
            items = soup.select('div.news-item, li.news-item, div.item')[:10]
            
            for item in items:
                title_elem = item.select_one('h2, h3, a.title, span')
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = item.select_one('a')
                    url = link.get('href', '') if link else ''
                    
                    news_list.append(NewsItem(
                        title=title,
                        content="",
                        source="新浪新闻",
                        url=url
                    ))
        
        return news_list
    
    def parse_generic(self, html: str, source_name: str, selectors: Dict[str, str]) -> List[NewsItem]:
        """通用解析方法"""
        news_list = []
        soup = BeautifulSoup(html, 'html.parser')
        
        articles = soup.select(selectors.get('selector', 'article, div.item, div.news-item'))[:10]
        
        for article in articles:
            try:
                title_elem = article.select_one(selectors.get('title_selector', 'h2, h3, .title'))
                content_elem = article.select_one(selectors.get('content_selector', 'p, .content, .desc'))
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href') if hasattr(title_elem, 'get') else ""
                    content = content_elem.get_text(strip=True)[:500] if content_elem else ""
                    
                    news_list.append(NewsItem(
                        title=title,
                        content=content,
                        source=source_name,
                        url=link or ""
                    ))
            except Exception as e:
                logger.debug(f"解析{source_name}文章失败: {e}")
                continue
        
        return news_list
    
    def crawl(self, source: dict) -> List[NewsItem]:
        """爬取指定新闻源"""
        name = source.get("name", "未知")
        url = source.get("url", "")
        
        logger.info(f"开始爬取: {name} - {url}")
        
        # 东方财富使用 Playwright
        if name == "东方财富":
            return self.crawl_eastmoney()
        
        html = self.fetch_page(url)
        if not html:
            logger.error(f"获取页面失败: {name}")
            return []
        
        # 根据新闻源选择解析方法
        parsers = {
            "36氪": self.parse_36kr,
            "知乎热榜": self.parse_zhihu,
            "东方财富": self.parse_eastmoney_raw,
            "新浪新闻": self.parse_sina_news,
            "头条新闻": self.parse_tenapi_news,
            "微博热搜": self.parse_weibo_hot,
        }
        
        parser = parsers.get(name)
        if parser:
            news_list = parser(html)
        else:
            news_list = self.parse_generic(html, name, source)
        
        logger.info(f"从{name}获取到{len(news_list)}条新闻")
        return news_list
    
    def crawl_all(self, sources: List[dict]) -> List[NewsItem]:
        """爬取所有新闻源"""
        all_news = []
        
        for source in sources:
            news = self.crawl(source)
            all_news.extend(news)
            time.sleep(1)  # 避免请求过快
        
        return all_news


class NewsSummarizer:
    """新闻内容清理和格式化"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """清理文本"""
        if not text:
            return ""
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        return text.strip()
    
    @staticmethod
    def format_news_for_ai(news_list: List[NewsItem]) -> str:
        """格式化新闻列表供AI分析"""
        if not news_list:
            return "今日暂无新闻更新。"
        
        formatted = []
        for i, news in enumerate(news_list, 1):
            formatted.append(f"【{i}】{news.title}")
            if news.content:
                formatted.append(f"   摘要: {NewsSummarizer.clean_text(news.content)[:200]}")
            if news.url:
                formatted.append(f"   链接: {news.url}")
            formatted.append("")
        
        return "\n".join(formatted)
