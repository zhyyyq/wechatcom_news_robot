"""新闻助手机器人主程序"""
import threading
import signal
import sys
import os
import time
import re
import hashlib
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Flask, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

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

task_status: dict = {}
news_cache: dict = {"data": [], "timestamp": 0}
NEWS_CACHE_TTL = 300

analyzer = create_analyzer(config.ai) if config.ai.api_key else None


def handle_message(msg: dict):
    """处理企业微信消息"""
    global news_cache
    content = msg.get("content", "").strip()
    chatid = msg.get("chatid", "")
    logger.info(f"收到消息: {content}")
    
    # 解析命令
    cmd, args = _parse_command(content)
    
    if cmd == "help":
        help_text = """📖 **新闻助手命令**

**获取新闻**
- `新闻` / `日报` - 获取综合新闻
- `新闻 + 关键词` - 按关键词筛选

**指定来源**
- `新闻 微博` - 只看微博
- `新闻 36氪` - 只看36氪

**常用命令**
- `刷新` - 强制刷新新闻缓存
- `状态` - 查看服务状态
- `帮助` - 显示此帮助"""
        wecom_bot.send_markdown(help_text, chatid)
        return
    
    if cmd == "status":
        status = f"✅ 服务正常\n📰 缓存新闻: {len(news_cache['data'])} 条\n🕐 缓存时间: {datetime.fromtimestamp(news_cache['timestamp']).strftime('%H:%M:%S') if news_cache['timestamp'] else '无'}"
        wecom_bot.send_markdown(status, chatid)
        return
    
    if cmd == "refresh":
        news_cache = {"data": [], "timestamp": 0}
        wecom_bot.send_markdown("🔄 缓存已刷新，正在获取新闻...", chatid)
        threading.Thread(target=_send_news, kwargs={"chatid": chatid, "user_prompt": args, "task_id": f"{chatid}_{int(time.time())}"}, daemon=True).start()
        return
    
    # 默认：获取新闻
    task_id = f"{chatid}_{int(time.time())}"
    task_status[task_id] = {"status": "pending", "chatid": chatid, "progress": "等待开始"}
    
    wecom_bot.send_markdown("📡 正在获取新闻...", chatid)
    threading.Thread(target=_send_news, kwargs={"chatid": chatid, "user_prompt": content, "task_id": task_id}, daemon=True).start()


def _parse_command(content: str):
    """解析命令"""
    content = content.strip().lower()
    
    if content in ["新闻", "日报", "资讯", "今日", "news", "daily", "获取新闻", "刷新"]:
        return ("news", "")
    if content in ["帮助", "help", "?"]:
        return ("help", "")
    if content in ["状态", "status"]:
        return ("status", "")
    if content.startswith("刷新"):
        return ("refresh", content[2:].strip())
    
    return ("news", content)


def _send_news(chatid: str = None, user_prompt: str = "", task_id: str = None, scheduled: bool = False):
    """发送新闻（带进度反馈）"""
    global news_cache
    try:
        if task_id:
            task_status[task_id] = {"status": "crawling", "chatid": chatid, "progress": "正在爬取新闻"}
        
        # 使用缓存或重新爬取
        news = _get_cached_news()
        
        if not news:
            wecom_bot.send_markdown("⚠️ 暂未获取到新闻，请稍后重试", chatid)
            _update_task_status(task_id, "failed")
            return

        if not analyzer:
            _send_raw_news(chatid, news)
            return

        filtered_news = _filter_news(news, user_prompt)
        
        status_msg = f"📥 已获取 {len(news)} 条新闻"
        if filtered_news != news:
            status_msg += f"，筛选后 {len(filtered_news)} 条"
        wecom_bot.send_markdown(status_msg + "，正在并行分析...", chatid)
        
        if task_id:
            task_status[task_id] = {
                "status": "analyzing",
                "chatid": chatid,
                "progress": f"分析中 0/{len(filtered_news)}",
                "total": len(filtered_news),
                "completed": 0
            }
        
        # 合并小任务：按内容长度分批，每批最多3000字符
        MAX_CHARS_PER_BATCH = 30000
        batches = []
        current_batch = []
        current_len = 0
        
        for item in filtered_news:
            item_len = len(item.content)
            if current_len + item_len > MAX_CHARS_PER_BATCH and current_batch:
                batch_names = ", ".join([item.source for item in current_batch])
                batch_content = "\n---\n".join([f"【{i.source}】{i.content[:500]}" for i in current_batch])
                batches.append((current_batch, batch_content, batch_names))
                current_batch = []
                current_len = 0
            current_batch.append(item)
            current_len += item_len
        
        if current_batch:
            batch_names = ", ".join([item.source for item in current_batch])
            batch_content = "\n---\n".join([f"【{i.source}】{i.content[:500]}" for i in current_batch])
            batches.append((current_batch, batch_content, batch_names))
        
        logger.info(f"按长度分批: {len(batches)} 批, 新闻数: {len(filtered_news)}")
        
        logger.info(f"合并为 {len(batches)} 个批次，每批最多{MAX_CHARS_PER_BATCH} chars")
        
        res = []
        completed = 0
        max_workers = min(len(batches), 8)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_batch = {
                executor.submit(analyzer.analyze_news, content, user_prompt): names
                for batch, content, names in batches
            }
            for future in as_completed(future_to_batch):
                try:
                    result = future.result(timeout=120)
                    res.append(result)
                    completed += 1
                    _update_task_status(task_id, "analyzing", completed=completed, total=len(batches))
                    wecom_bot.send_text(f"✅ {future_to_batch[future]} ({completed}/{len(batches)})", chatid)
                except Exception as e:
                    logger.error(f"批次分析失败: {e}")
        
        if not res:
            wecom_bot.send_markdown("⚠️ 新闻分析失败，请稍后重试", chatid)
            _update_task_status(task_id, "failed")
            return

        wecom_bot.send_markdown("📝 正在生成日报...", chatid)
        _update_task_status(task_id, "analyzing", progress="生成日报")
        
        # 汇总分析
        summary_prompt = f"用户提示: {user_prompt}" if user_prompt else ""
        report = analyzer.analyze_news(str(res), summary_prompt)
        
        if scheduled:
            report = f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')} 自动日报\n" + report
        
        wecom_bot.send_markdown(report, chatid)
        _update_task_status(task_id, "completed", progress="完成")

    except Exception as e:
        logger.error(f"发送新闻失败: {e}")
        wecom_bot.send_markdown(f"⚠️ 服务异常: {str(e)[:100]}", chatid)
        _update_task_status(task_id, "error", error=str(e))


def _update_task_status(task_id: str, status: str = None, progress: str = None, **kwargs):
    """更新任务状态"""
    if task_id and task_id in task_status:
        if status:
            task_status[task_id]["status"] = status
        if progress:
            task_status[task_id]["progress"] = progress
        task_status[task_id].update(kwargs)


def _send_raw_news(chatid: str, news: List[NewsItem]):
    """无AI分析时直接发送新闻列表"""
    if not news:
        wecom_bot.send_markdown("⚠️ 暂未获取到新闻", chatid)
        return

    lines = ["📰 新闻汇总"]
    for item in news[:10]:
        lines.append(f"\n【{item.source}】{item.title}")
        lines.append(f"{item.content[:150]}...")

    wecom_bot.send_markdown("\n".join(lines), chatid)


def _get_cached_news() -> List[NewsItem]:
    """获取新闻（带缓存）"""
    global news_cache
    now = time.time()
    if news_cache["data"] and (now - news_cache["timestamp"]) < NEWS_CACHE_TTL:
        logger.info(f"使用缓存新闻 {len(news_cache['data'])} 条")
        return news_cache["data"]

    news = crawl()
    if news:
        seen = set()
        unique_news = []
        for item in news:
            key = hashlib.md5(item.title.encode()).hexdigest()
            if key not in seen:
                seen.add(key)
                unique_news.append(item)
        news_cache = {"data": unique_news, "timestamp": now}
        logger.info(f"新闻去重后: {len(unique_news)}/{len(news)} 条")
        return unique_news
    return []


def _filter_news(news, user_prompt: str = ""):
    """根据用户提示过滤新闻"""
    if not user_prompt:
        return news
    
    # 检查是否指定了来源
    source_filters = []
    prompt_lower = user_prompt.lower()
    
    for source in config.news_sources:
        if source.name in prompt_lower or source.name.lower() in prompt_lower:
            source_filters.append(source.name)
    
    if source_filters:
        filtered = [n for n in news if n.source in source_filters]
        logger.info(f"来源过滤: {source_filters} -> {len(filtered)} 条")
        return filtered or news
    
    return news


def _scheduled_task():
    """定时任务"""
    logger.info("触发定时新闻推送")
    task_id = f"scheduled_{int(time.time())}"
    task_status[task_id] = {
        "status": "scheduled",
        "chatid": "broadcast",
        "progress": "定时任务开始"
    }
    _send_news(chatid=None, user_prompt="", task_id=task_id, scheduled=True)


@app.route("/api/sources", methods=["GET"])
def list_sources():
    """列出所有新闻源"""
    return jsonify({"code": 0, "data": [{"name": s.name, "url": s.url, "enabled": s.enabled} for s in config.news_sources]})


@app.route("/api/sources/<source_name>/toggle", methods=["POST"])
def toggle_source(source_name: str):
    """开关新闻源"""
    for s in config.news_sources:
        if s.name == source_name:
            s.enabled = not s.enabled
            return jsonify({"code": 0, "data": {"name": s.name, "enabled": s.enabled}})
    return jsonify({"code": 404, "msg": "新闻源不存在"})


@app.route("/api/cache/refresh", methods=["POST"])
def refresh_cache():
    """强制刷新缓存"""
    global news_cache
    news_cache = {"data": [], "timestamp": 0}
    return jsonify({"code": 0, "msg": "缓存已刷新"})


def _setup_signal_handlers():
    """设置信号处理器"""
    def handle_signal(signum, frame):
        logger.info(f"收到信号 {signum}，正在关闭...")
        if scheduler:
            scheduler.shutdown(wait=False)
        if wecom_bot:
            wecom_bot.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)


scheduler = None

if __name__ == "__main__":
    _setup_signal_handlers()
    
    logger.info("启动新闻机器人")
    
    # 启动企业微信长连接
    if config.wecom_bot.bot_id and config.wecom_bot.bot_secret:
        wecom_bot = WeComBot(config.wecom_bot, handle_message)
        wecom_bot.start()
        logger.info("企业微信长连接已启动")
    
    # 启动定时任务
    schedule_times = os.getenv("SCHEDULE_TIMES", "08:00,12:00,18:00")
    if schedule_times:
        scheduler = BackgroundScheduler()
        for t in schedule_times.split(","):
            h, m = map(int, t.strip().split(":"))
            scheduler.add_job(_scheduled_task, CronTrigger(hour=h, minute=m), id=f"scheduled_{t}")
            logger.info(f"定时任务已设置: {t}")
        scheduler.start()
    
    app.run(host=config.host, port=config.port, debug=config.debug, use_reloader=False)
