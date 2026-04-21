"""爬虫模块测试"""
import unittest
from crawler.news_crawler import NewsCrawler, NewsItem, NewsSummarizer


class TestNewsCrawler(unittest.TestCase):
    """测试新闻爬虫"""
    
    def setUp(self):
        self.crawler = NewsCrawler(timeout=10)
    
    def test_crawler_init(self):
        """测试爬虫初始化"""
        self.assertEqual(self.crawler.timeout, 10)
        self.assertEqual(self.crawler.retry_times, 3)
        self.assertIsNotNone(self.crawler.headers)
        self.assertIn("User-Agent", self.crawler.headers)
    
    def test_fetch_page_invalid_url(self):
        """测试获取无效页面"""
        result = self.crawler.fetch_page("https://invalid-url-that-does-not-exist-12345.com/")
        # 网络环境可能导致不同结果，只验证方法可用
        self.assertIn(result, [None, str])


class TestNewsSummarizer(unittest.TestCase):
    """测试新闻格式化"""
    
    def test_clean_text(self):
        """测试文本清理"""
        dirty_text = "这是   一个\n\n\n测试   \t文本"
        clean = NewsSummarizer.clean_text(dirty_text)
        self.assertEqual(clean, "这是 一个 测试 文本")
    
    def test_clean_text_empty(self):
        """测试空文本清理"""
        self.assertEqual(NewsSummarizer.clean_text(""), "")
        self.assertEqual(NewsSummarizer.clean_text(None), "")
    
    def test_format_news_for_ai(self):
        """测试新闻格式化"""
        news_list = [
            NewsItem(
                title="测试新闻1",
                content="这是测试内容",
                source="测试源",
                url="https://example.com/1"
            ),
            NewsItem(
                title="测试新闻2",
                content="",
                source="测试源2",
                url="https://example.com/2"
            )
        ]
        
        formatted = NewsSummarizer.format_news_for_ai(news_list)
        
        self.assertIn("【1】测试新闻1", formatted)
        self.assertIn("【2】测试新闻2", formatted)
        self.assertIn("这是测试内容", formatted)
        self.assertIn("https://example.com/1", formatted)
    
    def test_format_news_empty(self):
        """测试空新闻列表格式化"""
        result = NewsSummarizer.format_news_for_ai([])
        self.assertEqual(result, "今日暂无新闻更新。")


class TestNewsItem(unittest.TestCase):
    """测试新闻条目"""
    
    def test_news_item_creation(self):
        """测试新闻条目创建"""
        news = NewsItem(
            title="测试标题",
            content="测试内容",
            source="测试来源",
            url="https://example.com"
        )
        
        self.assertEqual(news.title, "测试标题")
        self.assertEqual(news.content, "测试内容")
        self.assertEqual(news.source, "测试来源")
        self.assertEqual(news.url, "https://example.com")
        self.assertIsNone(news.publish_time)
        self.assertIsNone(news.summary)


if __name__ == "__main__":
    unittest.main()
