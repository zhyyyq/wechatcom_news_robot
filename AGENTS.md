# AGENTS.md - News Manager Bot

## 项目概述

基于企业微信SDK长连接模式的新闻助手，自动爬取新闻、AI生成日报并推送到企业微信。

## 核心架构

```
app.py (Flask主程序)
├── NewsBot (核心业务类)
│   ├── NewsCrawler (爬虫模块)
│   ├── AI Analyzer (AI分析 - OpenAI/Zhipu/Moonshot)
│   └── WeComSender / WeComAPISender / WeComBot (三种推送方式)
├── WeComBot (长连接WebSocket机器人)
└── Flask API Routes (/api/*, /health, /wecom/callback)
```

## 关键命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行
python app.py

# 测试
python -m pytest tests/ -v
```

## 环境变量配置

| 变量 | 说明 | 必需 |
|------|------|------|
| `WECOM_BOT_ID` | 企业ID (长连接模式) | 长连接必需 |
| `WECOM_BOT_SECRET` | Bot Secret (长连接模式) | 长连接必需 |
| `WECOM_WEBHOOK_URL` | 群机器人Webhook | Webhook模式 |
| `WECOM_CORP_ID` | 企业ID | API推送时 |
| `WECOM_AGENT_ID` | 应用AgentID | API推送时 |
| `WECOM_SECRET` | 应用Secret | API推送时 |
| `AI_API_KEY` | AI密钥 | AI分析必需 |
| `AI_PROVIDER` | openai/zhipu/moonshot | 默认openai |
| `AI_MODEL` | 模型名 | 默认gpt-4o-mini |

## 三种推送模式优先级

`app.py` 中 `NewsBot._generate_and_send_report()` 的发送优先级：
1. **长连接Bot** (`wecom_bot`) - 最高优先级
2. **Webhook发送器** (`sender`)
3. **API发送器** (`api_sender`)

长连接模式在 `create_wecom_long_poll_bot()` 创建，需 `WECOM_BOT_ID` 和 `WECOM_BOT_SECRET`。

## WeComBot长连接关键实现

- 使用 `websocket-client` 库
- WebSocket URL: `wss://qyapi.weixin.qq.com/wxwork/callback/bot/{bot_id}?token={token}`
- 需要先通过 `https://qyapi.weixin.qq.com/cgi-bin/gettoken` 获取token
- ping_interval=20秒保持连接
- 自动重连机制: 5秒间隔重试

## 消息触发关键词

用户发送以下关键词会触发新闻生成：
- `新闻`, `日报`, `资讯`, `今日`, `news`, `daily`, `获取新闻`

## 新闻源配置

在 `config.py` 的 `CrawlerConfig.news_sources` 中配置：

```python
{
    "name": "36氪",
    "url": "https://36kr.com/",
    "selector": "div.article-item",
    "title_selector": "a.news-title",
    "content_selector": "div.article-content"
}
```

已知解析器: `parse_36kr()`, `parse_zhihu()`，其他使用 `parse_generic()`。

## AI分析器工厂函数

`ai/news_analyzer.py` 的 `create_analyzer(config)` 根据 provider 创建:
- `openai` → `NewsAnalyzer`
- `zhipu` → `ZhipuAnalyzer`
- `moonshot` → `MoonshotAnalyzer`

都使用 `openai` 库的 OpenAI 客户端（兼容不同 base_url）。

## API路由

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 服务状态 |
| `/health` | GET | 健康检查 |
| `/api/news/daily` | GET/POST | 获取/生成日报 |
| `/api/news/push` | POST | 推送日报到微信 |
| `/api/news/crawl` | POST | 仅爬取新闻 |
| `/api/news/send` | POST | 发送自定义消息 |
| `/wecom/callback` | GET/POST | 回调模式接收消息 |

## 日志

- 日志文件: `logs/news_manager.log`
- 使用 `utils/logger.py` 的 `setup_logger()`
- RotatingFileHandler: 10MB/文件，保留5个备份

## 关键Gotchas

1. **Bot懒初始化**: `WeComBot` 在 `app.before_request` 中首次请求时才初始化并启动，避免 `use_reloader=True` 导致重复初始化
2. **指数退避**: 爬虫重试使用 `2 ** attempt` 延迟
3. **Markdown截断**: Webhook markdown 超过4000字符会被截断
4. **长连接超时**: `WeComBotConfig.timeout` 默认30秒
5. **requests Session**: `NewsCrawler` 使用 Session 复用连接
6. **配置命名冲突**: `config.py` 中有两个 `WeComBotConfig` dataclass（一个在顶层，一个在 `wecom_bot` 属性下），但 `app.py` 导入的是 `wecom/bot.py` 中的版本

## 代码风格

- 使用 `@dataclass` 定义配置和数据结构
- 模块级单例: `config = load_config()` 在 `config.py` 底部
- 日志使用 `utils.logger.logger`
- 类型注解使用 `typing` 模块
