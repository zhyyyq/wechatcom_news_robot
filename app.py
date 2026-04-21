"""新闻助手机器人主程序"""
import threading
import signal
import sys
import os
from flask import Flask, jsonify

from config import config, WeComBotConfig, AIConfig
from crawler.news_crawler import crawl, NewsItem
from wecom.bot import WeComBot
from ai.news_analyzer import create_analyzer
from utils.logger import logger

app = Flask(__name__)
app.config['SECRET_KEY'] = config.secret_key

wecom_bot = None
analyzer = None

if config.ai.api_key:
    analyzer = create_analyzer(config.ai)


def handle_message(msg: dict):
    """处理企业微信消息"""
    content = msg.get("content", "").strip().lower()
    chatid = msg.get("chatid", "")
    
    trigger = ["新闻", "日报", "资讯", "今日", "news", "daily"]
    if not any(k in content for k in trigger):
        return
    
    logger.info(f"触发新闻获取: {content}")
    wecom_bot.send_text("收到！正在获取东方财富新闻...", chatid)
    threading.Thread(target=_send_news, kwargs={"chatid": chatid}, daemon=True).start()


def _send_news(chatid: str = None):
    news = crawl()
    if news:
        # 使用AI分析新闻
        if analyzer:
            report = analyzer.analyze_news(news[0].content)
            wecom_bot.send_markdown(report[:4000], chatid)
        else:
            wecom_bot.send_markdown(news[0].content[:4000], chatid)


@app.route("/")
def index():
    return jsonify({
        "status": "running",
        "source": "东方财富",
        "wecom": "connected" if wecom_bot and wecom_bot.is_connected else "disconnected"
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/news/daily")
def get_news():
    try:
        news = crawl()
        return jsonify({
            "success": True,
            "count": len(news),
            "data": [{"title": n.title, "content": n.content, "source": n.source, "url": n.url} for n in news]
        })
    except Exception as e:
        logger.error(f"获取新闻失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))
    signal.signal(signal.SIGTERM, lambda s, f: sys.exit(0))
    
    logger.info("启动新闻机器人 (东方财富)")
    
    # 启动企业微信长连接
    if config.wecom_bot.bot_id and config.wecom_bot.bot_secret:
        wecom_bot = WeComBot(config.wecom_bot, handle_message)
        wecom_bot.start()
        logger.info("企业微信长连接已启动")
    
    app.run(host=config.host, port=config.port, debug=config.debug, use_reloader=False)
