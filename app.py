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
    logger.info(f"触发新闻获取: {content}")
    wecom_bot.send_markdown("收到！正在获取新闻...", chatid)
    threading.Thread(target=_send_news, kwargs={"chatid": chatid, 'user_prompt': content }, daemon=True).start()


def _send_news(chatid: str = None, user_prompt: str = ""):
    news = crawl()
    if news:
        # 使用AI分析新闻
        res = []
        for news_item in news:
            # 逐个分析
            logger.info(f"正在分析: {news_item.title}")
            report = analyzer.analyze_news(str(news_item), user_prompt)
            res.append(report)
        # 总结
        report = analyzer.analyze_news(str(res), user_prompt)
        wecom_bot.send_markdown(report, chatid)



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
