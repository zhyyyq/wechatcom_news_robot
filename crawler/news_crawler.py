"""新闻爬虫模块"""
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime
import time
import re

from utils.logger import logger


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
        
        html = self.fetch_page(url)
        if not html:
            logger.error(f"获取页面失败: {name}")
            return []
        
        # 根据新闻源选择解析方法
        parsers = {
            "36氪": self.parse_36kr,
            "知乎热榜": self.parse_zhihu,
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
