"""配置文件"""
import os
from dataclasses import dataclass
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
class AppConfig:
    """应用配置"""
    host: str = "0.0.0.0"
    port: int = 5000
    debug: bool = False
    secret_key: str = "your-secret-key-change-in-production"
    wecom_bot: WeComBotConfig = None
    ai: AIConfig = None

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


def load_config():
    return AppConfig(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("DEBUG", "False").lower() == "true",
        secret_key=os.getenv("SECRET_KEY", "your-secret-key-change-in-production"),
    )


config = load_config()
