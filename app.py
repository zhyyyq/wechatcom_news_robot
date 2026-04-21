"""新闻助手机器人主程序"""
import threading
import signal
import sys
from flask import Flask, request, jsonify
from dataclasses import dataclass
from typing import Optional

from config import config, load_config
from crawler.news_crawler import NewsCrawler, NewsSummarizer
from ai.news_analyzer import create_analyzer
from wecom.bot import WeComBot, WeComBotConfig
from utils.logger import logger


@dataclass
class NewsBot:
    """新闻机器人"""
    
    crawler: NewsCrawler
    analyzer: Optional[object] = None
    wecom_bot: Optional[WeComBot] = None
    _last_frame: Optional[dict] = None
    _last_chatid: Optional[str] = None
    
    def __post_init__(self):
        # AI分析器
        if config.ai.api_key:
            self.analyzer = create_analyzer(config.ai)
    
    def set_wecom_bot(self, bot: WeComBot):
        """设置企业微信机器人(长连接)"""
        self.wecom_bot = bot
    
    def generate_daily_report(self) -> str:
        """生成每日新闻报告"""
        try:
            logger.info("开始生成每日新闻报告...")
            
            # 1. 爬取新闻
            news_list = self.crawler.crawl_all(config.crawler.news_sources)
            
            if not news_list:
                return "⚠️ 今日未能获取到新闻，请稍后重试。"
            
            logger.info(f"共获取到 {len(news_list)} 条新闻")
            
            # 2. AI分析生成日报
            if self.analyzer:
                daily_report = self.analyzer.analyze_news_items(news_list)
            else:
                # 无AI时返回原始新闻列表
                news_content = NewsSummarizer.format_news_for_ai(news_list)
                daily_report = f"📰 今日新闻日报\n\n{news_content}"
            
            return daily_report
            
        except Exception as e:
            logger.error(f"生成日报失败: {e}")
            return f"⚠️ 生成日报时发生错误: {str(e)}"
    
    def handle_message(self, message: dict):
        """处理接收到的消息"""
        try:
            msg_type = message.get("msg_type", "")
            content = message.get("content", "").strip().lower() if message.get("content") else ""
            from_user = message.get("from_user", "")
            chatid = message.get("chatid", "")
            
            logger.info(f"收到消息 from {from_user}: {content}")
            
            # 保存frame用于后续发送
            if message.get("frame"):
                self._last_frame = message["frame"]
                self._last_chatid = chatid
            
            # 检查触发关键词
            trigger_keywords = ["新闻", "日报", "资讯", "今日", "news", "daily", "获取新闻"]
            
            should_trigger = False
            
            if msg_type == "text" and content:
                if any(kw in content for kw in trigger_keywords):
                    should_trigger = True
            
            if should_trigger:
                # 先回复用户正在处理，然后后台生成报告
                if self.wecom_bot and self.wecom_bot.is_connected and chatid:
                    self.wecom_bot.send_text(f"收到！正在为您生成新闻日报，请稍候...", chatid)
                
                thread = threading.Thread(target=self._generate_and_send_report, kwargs={"chatid": chatid})
                thread.daemon = True
                thread.start()
                
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
    
    def _generate_and_send_report(self, chatid: str = None):
        """生成并发送报告"""
        try:
            report = self.generate_daily_report()
            
            if self.wecom_bot and self.wecom_bot.is_connected:
                self.wecom_bot.send_markdown(report, chatid)
            else:
                logger.warning("未配置企业微信机器人")
                print(report)  # 终端输出
                
        except Exception as e:
            logger.error(f"发送报告失败: {e}")
    
    def push_news(self):
        """主动推送新闻"""
        self._generate_and_send_report()


# 创建Flask应用
app = Flask(__name__)
app.config['SECRET_KEY'] = config.secret_key

# 全局变量
wecom_bot_instance = None


def create_wecom_long_poll_bot(bot: NewsBot) -> Optional[WeComBot]:
    """创建企业微信长连接机器人"""
    if not config.wecom_bot.bot_id or not config.wecom_bot.bot_secret:
        logger.warning("未配置企业微信Bot ID或Secret，跳过长连接模式")
        return None
    
    try:
        bot_config = WeComBotConfig(
            bot_id=config.wecom_bot.bot_id,
            bot_secret=config.wecom_bot.bot_secret,
            timeout=config.wecom_bot.timeout
        )
        
        wecom_bot = WeComBot(bot_config, bot.handle_message)
        bot.set_wecom_bot(wecom_bot)
        
        return wecom_bot
        
    except Exception as e:
        logger.error(f"创建企业微信机器人失败: {e}")
        return None


# 初始化机器人
bot = NewsBot(
    crawler=NewsCrawler(
        timeout=config.crawler.timeout,
        retry_times=config.crawler.retry_times,
        user_agent=config.crawler.user_agent
    )
)


def signal_handler(signum, frame):
    """处理退出信号"""
    logger.info("收到退出信号，正在停止服务...")
    if wecom_bot_instance:
        wecom_bot_instance.stop()
    sys.exit(0)


@app.before_request
def initialize_bot():
    """初始化企业微信长连接(只在首次请求时)"""
    global wecom_bot_instance
    
    if wecom_bot_instance is None and hasattr(config, 'wecom_bot'):
        wecom_bot_instance = create_wecom_long_poll_bot(bot)
        if wecom_bot_instance:
            wecom_bot_instance.start()
            logger.info("企业微信长连接机器人已启动")


@app.route("/")
def index():
    """首页"""
    return jsonify({
        "name": "新闻助手机器人",
        "status": "running",
        "wecom_bot": "connected" if wecom_bot_instance else "not_configured",
        "endpoints": {
            "push_news": "/api/news/push",
            "health": "/health"
        }
    })


@app.route("/health")
def health():
    """健康检查"""
    return jsonify({
        "status": "healthy",
        "wecom_bot": "connected" if wecom_bot_instance else "not_configured"
    })


@app.route("/api/news/daily", methods=["GET", "POST"])
def get_daily_news():
    """API获取每日新闻"""
    try:
        report = bot.generate_daily_report()
        return jsonify({
            "success": True,
            "data": report
        })
    except Exception as e:
        logger.error(f"API获取新闻失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/news/push", methods=["POST"])
def push_news():
    """API推送新闻到企业微信"""
    try:
        report = bot.generate_daily_report()
        
        if not wecom_bot_instance:
            return jsonify({
                "success": False,
                "error": "未配置企业微信机器人"
            }), 400
        
        success = wecom_bot_instance.send_markdown(report)
        
        return jsonify({
            "success": success,
            "message": "推送成功" if success else "推送失败"
        })
        
    except Exception as e:
        logger.error(f"推送新闻失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/news/crawl", methods=["POST"])
def crawl_news():
    """API爬取新闻（不经过AI分析）"""
    try:
        news_list = bot.crawler.crawl_all(config.crawler.news_sources)
        
        news_data = [
            {
                "title": news.title,
                "content": news.content,
                "source": news.source,
                "url": news.url
            }
            for news in news_list
        ]
        
        return jsonify({
            "success": True,
            "count": len(news_data),
            "data": news_data
        })
        
    except Exception as e:
        logger.error(f"爬取新闻失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/news/send", methods=["POST"])
def send_custom_message():
    """API发送自定义消息"""
    try:
        data = request.get_json()
        
        if not data or "content" not in data:
            return jsonify({
                "success": False,
                "error": "缺少content参数"
            }), 400
        
        if not wecom_bot_instance:
            return jsonify({
                "success": False,
                "error": "未配置企业微信机器人"
            }), 400
        
        content = data["content"]
        msg_type = data.get("type", "text")
        
        if msg_type == "markdown":
            success = wecom_bot_instance.send_markdown(content)
        else:
            success = wecom_bot_instance.send_text(content)
        
        return jsonify({
            "success": success,
            "message": "发送成功" if success else "发送失败"
        })
        
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


if __name__ == "__main__":
    # 注册信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("=" * 50)
    logger.info("启动新闻助手机器人...")
    logger.info("=" * 50)
    logger.info(f"企业微信Bot(长连接): {'已配置' if config.wecom_bot.bot_id else '未配置'}")
    logger.info(f"AI分析: {'已配置' if config.ai.api_key else '未配置'}")
    logger.info(f"爬虫新闻源: {len(config.crawler.news_sources)} 个")
    logger.info("=" * 50)
    
    # 启动企业微信长连接机器人
    wecom_bot_instance = create_wecom_long_poll_bot(bot)
    if wecom_bot_instance:
        wecom_bot_instance.start()
        logger.info("企业微信长连接机器人已启动")
    
    # 启动Flask服务
    app.run(
        host=config.host,
        port=config.port,
        debug=config.debug,
        use_reloader=False  # 避免重复初始化
    )
