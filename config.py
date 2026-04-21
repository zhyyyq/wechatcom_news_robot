"""配置文件"""
import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class WeComBotConfig:
    """企业微信机器人配置"""
    bot_id: str = ""
    bot_secret: str = ""
    timeout: int = 30


@dataclass
class AIConfig:
    """AI配置"""
    provider: str = "minimax"
    api_key: str = ""
    model: str = "MiniMax-Text-01"
    base_url: str = "https://api.minimax.chat/v1"
    temperature: float = 0.7


@dataclass
class NewsSource:
    """新闻源配置"""
    name: str
    url: str
    enabled: bool = True


@dataclass
class AppConfig:
    """应用配置"""
    host: str = "0.0.0.0"
    port: int = 5000
    debug: bool = False
    secret_key: str = "your-secret-key-change-in-production"
    wecom_bot: WeComBotConfig = None
    ai: AIConfig = None
    news_sources: List[NewsSource] = field(default_factory=list)

    def __post_init__(self):
        if self.wecom_bot is None:
            self.wecom_bot = WeComBotConfig(
                bot_id=os.getenv("WECOM_BOT_ID", ""),
                bot_secret=os.getenv("WECOM_BOT_SECRET", ""),
            )
        if self.ai is None:
            self.ai = AIConfig(
                provider=os.getenv("AI_PROVIDER", "minimax"),
                api_key=os.getenv("AI_API_KEY", ""),
                model=os.getenv("AI_MODEL", "MiniMax-Text-01"),
                base_url=os.getenv("AI_BASE_URL", "https://api.minimax.chat/v1"),
            )
        if not self.news_sources:
            self.news_sources = [
                NewsSource("东方财富", "https://www.eastmoney.com/default.html"),
                NewsSource("微博热搜", "https://s.weibo.com/top/summary?cate=realtimehot"),
                NewsSource("百度热搜", "https://www.baidu.com/"),
                NewsSource("知乎热榜", "https://www.zhihu.com/hot"),
                NewsSource("36氪", "https://36kr.com/"),
                NewsSource("腾讯新闻", "https://news.qq.com/"),
                NewsSource("网易新闻", "https://news.163.com/"),
                NewsSource("新浪财经", "https://finance.sina.com.cn/"),
            ]


def load_config():
    cfg = AppConfig(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("DEBUG", "False").lower() == "true",
        secret_key=os.getenv("SECRET_KEY", "your-secret-key-change-in-production"),
    )
    # 从环境变量覆盖新闻源（逗号分隔的URL列表）
    sources_env = os.getenv("NEWS_SOURCES", "")
    if sources_env:
        cfg.news_sources = []
        for line in sources_env.split("|"):
            if "::" in line:
                name, url = line.split("::", 1)
                enabled = not url.startswith("[disabled]")
                url = url.lstrip("[disabled]")
                cfg.news_sources.append(NewsSource(name=name.strip(), url=url.strip(), enabled=enabled))
    return cfg


config = load_config()
