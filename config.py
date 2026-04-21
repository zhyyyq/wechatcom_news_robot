"""配置文件"""
import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv

load_dotenv()  # 加载环境变量

@dataclass
class WeComBotConfig:
    """企业微信智能机器人配置(长连接)"""
    bot_id: str = ""   # 企业ID/ CorpID
    bot_secret: str = ""  # Bot Secret
    timeout: int = 30  # 超时时间(秒)


@dataclass
class WeComConfig:
    """企业微信配置"""
    corp_id: str = ""  # 企业ID
    agent_id: str = ""  # 应用AgentID
    secret: str = ""  # 应用Secret
    webhook_url: str = ""  # 企业微信群机器人的Webhook地址
    token: str = ""  # 接收消息的Token
    encoding_aes_key: str = ""  # 接收消息的EncodingAESKey
    bot_id: str = "aibXo716_1tIfrwmBzqGvDiuvombf359N8n"  # Bot ID (长连接)
    bot_secret: str = "19cpuTHRc90clLvTDOLMmY6zMoyzMRiApSyBtxUELH9"  # Bot Secret (长连接)


@dataclass
class CrawlerConfig:
    """爬虫配置"""
    news_sources: List[dict] = None  # 新闻源列表
    timeout: int = 30  # 请求超时时间(秒)
    retry_times: int = 3  # 重试次数
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def __post_init__(self):
        if self.news_sources is None:
            self.news_sources = [
                {
                    "name": "36氪",
                    "url": "https://36kr.com/",
                    "selector": "div.article-item",
                    "title_selector": "a.news-title",
                    "content_selector": "div.article-content"
                },
                {
                    "name": "知乎热榜",
                    "url": "https://www.zhihu.com/hot",
                    "selector": "div.List-item",
                    "title_selector": "h2",
                    "content_selector": "div.RichText"
                }
            ]


@dataclass
class AIConfig:
    """AI配置"""
    provider: str = "openai"  # AI提供商: openai, zhipu, moonshot
    api_key: str = ""  # API密钥
    model: str = "gpt-4o-mini"  # 模型名称
    base_url: str = "https://api.openai.com/v1"  # API地址
    temperature: float = 0.7  # 生成温度


@dataclass
class AppConfig:
    """应用配置"""
    host: str = "0.0.0.0"
    port: int = 5000
    debug: bool = False
    secret_key: str = "your-secret-key-change-in-production"
    log_level: str = "INFO"


def load_config():
    """从环境变量加载配置"""
    config = AppConfig()
    
    # 企业微信配置
    config.wecom = WeComConfig(
        corp_id=os.getenv("WECOM_CORP_ID", ""),
        agent_id=os.getenv("WECOM_AGENT_ID", ""),
        secret=os.getenv("WECOM_SECRET", ""),
        webhook_url=os.getenv("WECOM_WEBHOOK_URL", ""),
        token=os.getenv("WECOM_TOKEN", ""),
        encoding_aes_key=os.getenv("WECOM_ENCODING_AES_KEY", ""),
        bot_id=os.getenv("WECOM_BOT_ID", ""),
        bot_secret=os.getenv("WECOM_BOT_SECRET", "")
    )
    
    # 企业微信Bot配置(长连接)
    config.wecom_bot = WeComBotConfig(
        bot_id=os.getenv("WECOM_BOT_ID", ""),
        bot_secret=os.getenv("WECOM_BOT_SECRET", ""),
        timeout=int(os.getenv("WECOM_BOT_TIMEOUT", "30"))
    )
    
    # 爬虫配置
    config.crawler = CrawlerConfig(
        timeout=int(os.getenv("CRAWLER_TIMEOUT", "30")),
        retry_times=int(os.getenv("CRAWLER_RETRY", "3"))
    )
    
    # AI配置
    config.ai = AIConfig(
        provider=os.getenv("AI_PROVIDER", "openai"),
        api_key=os.getenv("AI_API_KEY", ""),
        model=os.getenv("AI_MODEL", "gpt-4o-mini"),
        base_url=os.getenv("AI_BASE_URL", "https://api.openai.com/v1")
    )
    
    return config


# 全局配置实例
config = load_config()
