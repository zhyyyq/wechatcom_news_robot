"""配置测试"""
import unittest
import os
from config import WeComConfig, CrawlerConfig, AIConfig, AppConfig, load_config


class TestWeComConfig(unittest.TestCase):
    """测试企业微信配置"""
    
    def test_default_values(self):
        """测试默认值"""
        config = WeComConfig()
        
        self.assertEqual(config.corp_id, "")
        self.assertEqual(config.agent_id, "")
        self.assertEqual(config.secret, "")
        self.assertEqual(config.webhook_url, "")


class TestCrawlerConfig(unittest.TestCase):
    """测试爬虫配置"""
    
    def test_default_values(self):
        """测试默认值"""
        config = CrawlerConfig()
        
        self.assertEqual(config.timeout, 30)
        self.assertEqual(config.retry_times, 3)
        self.assertIsNotNone(config.news_sources)
        self.assertGreater(len(config.news_sources), 0)
    
    def test_custom_values(self):
        """测试自定义值"""
        config = CrawlerConfig(timeout=60, retry_times=5)
        
        self.assertEqual(config.timeout, 60)
        self.assertEqual(config.retry_times, 5)


class TestAIConfig(unittest.TestCase):
    """测试AI配置"""
    
    def test_default_values(self):
        """测试默认值"""
        config = AIConfig()
        
        self.assertEqual(config.provider, "openai")
        self.assertEqual(config.model, "gpt-4o-mini")
        self.assertEqual(config.temperature, 0.7)


class TestLoadConfig(unittest.TestCase):
    """测试配置加载"""
    
    def test_load_config_with_env(self):
        """测试从环境变量加载配置"""
        os.environ["WECOM_CORP_ID"] = "test_corp_id"
        os.environ["AI_API_KEY"] = "test_api_key"
        
        config = load_config()
        
        self.assertEqual(config.wecom.corp_id, "test_corp_id")
        self.assertEqual(config.ai.api_key, "test_api_key")
        
        # 清理
        del os.environ["WECOM_CORP_ID"]
        del os.environ["AI_API_KEY"]


if __name__ == "__main__":
    unittest.main()
