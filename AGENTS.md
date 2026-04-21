# AGENTS.md - News Manager Bot

## 项目概述

基于企业微信 SDK **长连接模式**的新闻助手，自动爬取多源新闻、AI 生成日报并推送到企业微信。

> **入口说明**: 仅通过企业微信长连接接收用户消息并推送日报，不提供 HTTP API 入口。

## 核心架构

```
app.py (主程序)
├── WeComBot (企业微信长连接 WebSocket 机器人)
│   └── aibot SDK / WSClient
├── NewsCrawler (并行爬虫模块)
│   └── Playwright + Chromium 渲染抓取
├── NewsAnalyzer (AI 新闻分析)
│   └── MiniMax-Text-01 / OpenAI 兼容 API
└── 定时任务 (APScheduler)
```

## 关键命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行
python app.py

# 安装 Playwright 浏览器
playwright install chromium
```

## 环境变量配置

| 变量 | 说明 | 必需 |
|------|------|------|
| `WECOM_BOT_ID` | 企业微信机器人 ID | ✅ 必需 |
| `WECOM_BOT_SECRET` | 机器人密钥 | ✅ 必需 |
| `AI_API_KEY` | MiniMax API 密钥 | ✅ 必需 |
| `AI_MODEL` | 模型名 | 默认 MiniMax-Text-01 |
| `AI_BASE_URL` | API 地址 | 默认 https://api.minimax.chat/v1 |
| `SCHEDULE_TIMES` | 定时推送时间（逗号分隔） | 默认 08:00,12:00,18:00 |

## 新闻源配置

默认 25 个新闻源，支持环境变量配置：

```bash
# 格式: 名称::URL|名称::URL|[disabled]名称::URL(禁用)
NEWS_SOURCES=东方财富::https://www.eastmoney.com|BBC中文::https://www.bbc.com/zhongwen/simp
```

### 内置新闻源（25 个）

**财经类（5）**: 东方财富、新浪财经、凤凰财经、和讯网、中国外汇网

**热点类（9）**: 微博热搜、百度热搜、腾讯新闻、网易新闻、澎湃新闻、界面新闻、钛媒体、虎嗅、财经网

**国际类（11）**: BBC中文、联合早报、纽约时报中文、金融时报中文、路透社中文、德国之声中文、法广中文、日本共同社、韩联社中文、俄罗斯卫星通讯社

## 用户命令（企业微信发送）

| 命令 | 说明 |
|------|------|
| `新闻` / `日报` | 获取综合新闻 |
| `新闻 关键词` | 按关键词筛选 |
| `新闻 微博` | 只看微博来源 |
| `刷新` | 强制刷新缓存 |
| `状态` | 查看服务状态 |
| `帮助` | 显示帮助 |

## 核心模块

### WeComBot (wecom/bot.py)

- 使用 `aibot` SDK 的 `WSClient`
- 在独立线程运行 asyncio 事件循环
- 支持 `send_markdown()` 和 `send_text()` 发送消息
- 自动重连机制（通过 SDK 内部处理）

### NewsCrawler (crawler/news_crawler.py)

- 使用 Playwright + Chromium 渲染抓取（支持动态页面）
- `asyncio.gather` 并行爬取所有新闻源
- `NewsItem` 数据类：title, content, source, url, publish_time
- `NewsSummarizer` 工具类格式化 AI 输入

### NewsAnalyzer (ai/news_analyzer.py)

- OpenAI 兼容接口，调用 MiniMax API
- `analyze_news(content, user_prompt)` 生成 Markdown 日报
- 自动去除 `</think>` 标签（Think 模型的思考过程）

## 消息处理流程

```
企业微信用户发送消息
    │
    ▼
WeComBot WebSocket 接收
    │
    ▼
handle_message() 解析命令
    │
    ├─ "帮助" → 发送帮助 Markdown
    ├─ "状态" → 发送缓存状态
    ├─ "刷新" → 清空缓存 → _send_news()
    └─ 其他   → _send_news()
                │
                ▼
        _get_cached_news()
        (检查缓存是否有效)
                │
                ▼
        crawl() 爬取新闻
                │
                ▼
        MD5 去重 + _filter_news() 过滤
                │
                ▼
        按内容长度分批（3万字/批）
                │
                ▼
        ThreadPoolExecutor 并行 AI 分析
                │
                ▼
        汇总生成日报
                │
                ▼
        send_markdown() 推送日报
```

## 定时任务

使用 APScheduler BackgroundScheduler + CronTrigger，每日按 `SCHEDULE_TIMES` 设置的时间自动推送新闻。

| 配置项 | 说明 |
|--------|------|
| 调度器 | BackgroundScheduler（后台运行） |
| 触发器 | CronTrigger（精确到分钟） |
| 时间格式 | HH:MM，逗号分隔多个时间点 |
| 默认时间 | 08:00, 12:00, 18:00 |

**定时推送流程**:
```
定时触发 _scheduled_task()
    │
    ▼
_send_news(scheduled=True)
    │
    ▼
自动在日报前添加时间戳: "📅 2026-04-21 08:00 自动日报"
    │
    ▼
send_markdown() 推送
```

## 日志

- 日志文件: `logs/news_manager.log`
- RotatingFileHandler: 10MB/文件，保留 5 个备份

## 关键 Gotchas

1. **唯一入口**: 仅通过企业微信长连接接收消息，不提供 HTTP API
2. **Playwright 依赖**: 首次运行需要 `playwright install chromium`
3. **异步爬虫**: `crawl()` 使用 `asyncio.run()` 阻塞调用
4. **内容截断**: Playwright 抓取时截断到 3000 字符
5. **Think 模型**: MiniMax-Text-01 会输出 `</think>` 标签，已自动去除
6. **API 兼容**: 使用 OpenAI SDK 兼容 MiniMax API

## 代码风格

- 使用 `@dataclass` 定义配置和数据结构
- 模块级单例: `config = load_config()` 在 `config.py` 底部
- 日志使用 `utils.logger.logger`
- 类型注解使用 `typing` 模块
