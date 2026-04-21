"""新闻助手机器人主程序"""
import threading
import signal
import sys
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, jsonify

from config import config, WeComBotConfig, AIConfig
from crawler.news_crawler import crawl, NewsItem
from wecom.bot import WeComBot
from ai.news_analyzer import create_analyzer
from utils.logger import logger

app = Flask(__name__)
app.config['SECRET_KEY'] = config.secret_key


@app.route("/api/task/<task_id>", methods=["GET"])
def get_task_status(task_id):
    """查询任务状态"""
    if task_id in task_status:
        return jsonify({"code": 0, "data": task_status[task_id]})
    return jsonify({"code": 404, "msg": "任务不存在"})


@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    """列出所有任务"""
    return jsonify({"code": 0, "data": list(task_status.items())[-10:]})


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "running", "bot_connected": wecom_bot.is_connected if wecom_bot else False})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


wecom_bot = None
analyzer = None

# 任务状态跟踪
task_status = {}

if config.ai.api_key:
    analyzer = create_analyzer(config.ai)


def handle_message(msg: dict):
    """处理企业微信消息"""
    content = msg.get("content", "").strip().lower()
    chatid = msg.get("chatid", "")
    logger.info(f"触发新闻获取: {content}")
    
    task_id = f"{chatid}_{int(time.time())}"
    task_status[task_id] = {"status": "pending", "chatid": chatid, "progress": "等待开始"}
    
    wecom_bot.send_markdown("收到！正在获取新闻...", chatid)
    threading.Thread(target=_send_news, kwargs={"chatid": chatid, "user_prompt": content, "task_id": task_id}, daemon=True).start()


def _send_news(chatid: str = None, user_prompt: str = "", task_id: str = None):
    """发送新闻（带进度反馈）"""
    try:
        if task_id:
            task_status[task_id] = {"status": "crawling", "chatid": chatid, "progress": "正在爬取新闻"}
        
        wecom_bot.send_markdown("📡 正在获取新闻...", chatid)
        news = crawl()
        
        if not news:
            wecom_bot.send_markdown("⚠️ 暂未获取到新闻，请稍后重试", chatid)
            if task_id:
                task_status[task_id]["status"] = "failed"
            return
        
        wecom_bot.send_markdown(f"📥 已获取 {len(news)} 条新闻，正在并行分析...", chatid)
        
        if task_id:
            task_status[task_id] = {"status": "analyzing", "chatid": chatid, "progress": f"分析中 0/{len(news)}", "total": len(news), "completed": 0}
        
        # 并行AI分析
        res = []
        completed = 0
        with ThreadPoolExecutor(max_workers=min(len(news), 4)) as executor:
            future_to_item = {executor.submit(analyzer.analyze_news, str(item), user_prompt): item for item in news}
            for future in as_completed(future_to_item):
                try:
                    result = future.result(timeout=90)
                    res.append(result)
                    completed += 1
                    if task_id:
                        task_status[task_id]["completed"] = completed
                        task_status[task_id]["progress"] = f"分析中 {completed}/{len(news)}"
                    wecom_bot.send_markdown(f"✅ {future_to_item[future].title} 分析完成 ({completed}/{len(news)})", chatid)
                except Exception as e:
                    logger.error(f"分析失败: {e}")
                    wecom_bot.send_markdown(f"❌ 分析超时或失败", chatid)
        
        if not res:
            wecom_bot.send_markdown("⚠️ 新闻分析失败，请稍后重试", chatid)
            if task_id:
                task_status[task_id]["status"] = "failed"
            return
        
        wecom_bot.send_markdown("📝 正在生成日报...", chatid)
        if task_id:
            task_status[task_id]["progress"] = "生成日报"
        
        report = analyzer.analyze_news(str(res), user_prompt)
        wecom_bot.send_markdown(report, chatid)
        
        if task_id:
            task_status[task_id]["status"] = "completed"
            task_status[task_id]["progress"] = "完成"
        
    except Exception as e:
        logger.error(f"发送新闻失败: {e}")
        wecom_bot.send_markdown(f"⚠️ 服务异常: {str(e)[:100]}", chatid)
        if task_id:
            task_status[task_id]["status"] = "error"
            task_status[task_id]["error"] = str(e)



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
