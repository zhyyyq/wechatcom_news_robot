# AGENTS.md - News Manager Bot

## 项目概述

基于企业微信SDK长连接模式的新闻助手，自动爬取多源新闻、AI生成日报并推送到企业微信。

## 核心架构

```
app.py (Flask主程序 + 定时任务)
├── WeComBot (企业微信长连接WebSocket机器人)
├── NewsCrawler (并行爬虫模块)
├── AIAnalyzer (MiniMax/其他AI新闻分析)
└── Flask API Routes
```

## 关键命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行
python app.py

# 安装Playwright浏览器
playwright install chromium
```

## 环境变量配置

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `WECOM_BOT_ID` | 企业ID (长连接模式) | 必需 |
| `WECOM_BOT_SECRET` | Bot Secret (长连接模式) | 必需 |
| `AI_API_KEY` | AI密钥 | 必需 |
| `AI_MODEL` | 模型名 | MiniMax-Text-01 |
| `AI_BASE_URL` | API地址 | https://api.minimax.chat/v1 |
| `SCHEDULE_TIMES` | 定时推送时间(逗号分隔) | 08:00,12:00,18:00 |
| `NEWS_SOURCES` | 自定义新闻源 | 见下方 |
| `HOST` | 服务地址 | 0.0.0.0 |
| `PORT` | 服务端口 | 5000 |

## 新闻源配置

默认25个新闻源，支持环境变量配置：

```bash
# 格式: 名称::URL|名称::URL|[disabled]名称::URL(禁用)
NEWS_SOURCES=东方财富::https://...|BBC中文::https://...|[disabled]某源::https://...
```

## 用户命令

| 命令 | 说明 |
|------|------|
| `新闻` / `日报` | 获取综合新闻 |
| `新闻 关键词` | 按关键词筛选 |
| `新闻 微博` | 只看微博来源 |
| `刷新` | 强制刷新缓存 |
| `状态` | 查看服务状态 |
| `帮助` | 显示帮助 |

## API路由

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 服务状态 |
| `/health` | GET | 健康检查 |
| `/api/sources` | GET | 列出新闻源 |
| `/api/sources/<name>/toggle` | POST | 开关新闻源 |
| `/api/task/<id>` | GET | 查询任务状态 |
| `/api/tasks` | GET | 列出最近任务 |
| `/api/cache/refresh` | POST | 刷新缓存 |

## 性能优化

- **并行爬取**: asyncio.gather 并行爬取所有新闻源
- **并行分析**: ThreadPoolExecutor 并行调用AI分析
- **新闻去重**: MD5哈希去重重复标题
- **缓存机制**: 5分钟TTL缓存避免重复爬取

## 定时任务

使用 APScheduler CronTrigger，每日按 `SCHEDULE_TIMES` 设置的时间自动推送新闻。

## 日志

- 日志文件: `logs/news_manager.log`
- RotatingFileHandler: 10MB/文件，保留5个备份
