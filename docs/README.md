# 新闻助手系统 - 产品介绍文档

## 1. 产品概述

**新闻助手**是一款基于企业微信长连接 SDK 的智能新闻聚合机器人，通过 Playwright 爬取多源新闻，AI 生成结构化日报，并实时推送到企业微信。

> **入口说明**: 仅通过企业微信长连接接收用户消息并推送日报，不提供 HTTP API 入口。

### 核心价值

| 特性 | 说明 |
|------|------|
| 长连接推送 | WebSocket 实时推送，延迟 <1 秒 |
| 多源聚合 | 整合 25+ 权威媒体，覆盖财经、热点、国际 |
| 智能爬虫 | Playwright 渲染抓取，支持动态页面 |
| AI 生成 | MiniMax 模型生成结构化 Markdown 日报 |

---

## 2. 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                      用户（企业微信）                          │
└────────────────────────────┬─────────────────────────────────┘
                              │ 消息/指令
                              ▼
┌──────────────────────────────────────────────────────────────┐
│            企业微信 WebSocket 长连接                           │
│            aibot SDK / WSClient                              │
│            (wecom/bot.py)                                    │
└────────────────────────────┬─────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│                     主程序 (app.py)                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │ 消息处理器  │  │ 定时任务    │  │ 状态管理                │ │
│  │handle_message│ │ APScheduler │  │ 缓存/任务状态           │ │
│  └─────────────┘  │ CronTrigger │  └─────────────────────────┘ │
│                    └─────────────┘                            │
└───────────┬────────────┬─────────────────┬───────────────────┘
            │            │                 │
            ▼            ▼                 ▼
┌─────────────────┐ ┌───────────┐ ┌─────────────────┐
│  NewsCrawler    │ │ AI模块    │ │   缓存模块      │
│  (并行爬虫)     │ │(NewsAnalyzer)│ │ (5分钟TTL)     │
│                 │ │           │ │                 │
│  Playwright     │ │ MiniMax   │ │ MD5去重         │
│  Chromium       │ │ Text-01   │ │                 │
└─────────────────┘ └───────────┘ └─────────────────┘
```

---

## 3. 核心模块

### 3.1 WeComBot（企业微信长连接）

**文件**: `wecom/bot.py`

| 方法 | 说明 |
|------|------|
| `start()` | 在独立线程启动 asyncio 事件循环 |
| `stop()` | 断开连接并停止 |
| `send_markdown(content, chatid)` | 发送 Markdown 消息 |
| `send_text(content, chatid)` | 发送文本消息 |
| `is_connected` | 属性：连接状态 |

**连接流程**:
1. 创建 `WSClientOptions(bot_id, secret)`
2. 实例化 `WSClient`
3. 注册事件处理器 `on("message.text", ...)`
4. `await client.connect()`

### 3.2 NewsCrawler（新闻爬虫）

**文件**: `crawler/news_crawler.py`

| 组件 | 说明 |
|------|------|
| `NewsItem` | 数据类：title, content, source, url, publish_time |
| `NewsSummarizer` | 静态工具：将新闻列表格式化为 AI 输入 |
| `crawl()` | 主函数：使用 Playwright 并行爬取 |
| `fetch_all()` | 异步函数：asyncio.gather 并发抓取 |

**爬取流程**:
```
asyncio.run(fetch_all(sources))
    │
    ▼
asyncio.gather(*[fetch_one(name, url) for name, url in sources])
    │
    ▼
Playwright Chromium → page.goto() → page.inner_text()
    │
    ▼
返回 List[NewsItem]
```

### 3.3 NewsAnalyzer（AI 分析）

**文件**: `ai/news_analyzer.py`

| 方法 | 说明 |
|------|------|
| `analyze_news(news_content, user_prompt)` | 分析文本内容 |
| `analyze_news_items(news_list)` | 直接分析 NewsItem 列表 |

**Prompt 格式**:
```
📰 今日新闻日报
━━━━━━━━━━━━━━━━━━

【科技/商业/社会/其他】新闻标题
• 要点1：简要说明
• 要点2：简要说明

📌 总结：整体趋势或影响
```

---

## 4. 新闻源（25 个）

### 财经类（5 个）
| 来源 | URL |
|------|-----|
| 东方财富 | https://www.eastmoney.com/default.html |
| 新浪财经 | https://finance.sina.com.cn/ |
| 凤凰财经 | https://finance.ifeng.com/ |
| 和讯网 | https://www.hexun.com/ |
| 中国外汇网 | https://www.chinamoney.com.cn/chinese/index.html |

### 热点类（9 个）
| 来源 | URL |
|------|-----|
| 微博热搜 | https://s.weibo.com/top/summary?cate=realtimehot |
| 百度热搜 | https://top.baidu.com/board?tab=realtime |
| 腾讯新闻 | https://news.qq.com/ |
| 网易新闻 | https://news.163.com/ |
| 澎湃新闻 | https://www.thepaper.cn/ |
| 界面新闻 | https://www.jiemian.com/ |
| 钛媒体 | https://www.tmtpost.com/ |
| 虎嗅 | https://www.huxiu.com/ |
| 财经网 | https://www.caing.com/ |

### 国际类（11 个）
| 来源 | URL |
|------|-----|
| BBC中文 | https://www.bbc.com/zhongwen/simp |
| 联合早报 | https://www.zaobao.com/ |
| 纽约时报中文 | https://cn.nytimes.com/ |
| 金融时报中文 | https://www.ftchinese.com/ |
| 路透社中文 | https://www.reuters.com/ |
| 德国之声中文 | https://www.dw.com/zh/ |
| 法广中文 | https://www.rfi.fr/cn/ |
| 日本共同社 | https://china.kyodonews.net/ |
| 韩联社中文 | https://cn.yna.co.kr/ |
| 俄罗斯卫星通讯社 | https://sputniknews.cn/ |

---

## 5. 用户交互

### 5.1 命令列表（企业微信发送）

| 命令 | 说明 | 示例 |
|------|------|------|
| `新闻` / `日报` | 获取综合新闻 | `新闻` |
| `新闻 + 关键词` | 按关键词筛选 | `新闻 AI` |
| `新闻 + 来源名` | 指定来源 | `新闻 微博` |
| `刷新` | 强制刷新缓存 | `刷新` |
| `状态` | 查看服务状态 | `状态` |
| `帮助` | 显示帮助信息 | `帮助` |

### 5.2 消息处理流程

```
企业微信用户发送消息
       │
       ▼
┌─────────────────┐
│ handle_message() │
└────────┬────────┘
         │
         ├─ "帮助" ──→ 发送帮助 Markdown
         │
         ├─ "状态" ──→ 发送缓存状态
         │
         ├─ "刷新" ──→ 清空缓存 → _send_news()
         │
         └─ 其他 ────→ _send_news()
                      │
                      ▼
               ┌─────────────────┐
               │ _get_cached_news │
               └────────┬────────┘
                        │
         ┌──────────────┴──────────────┐
         │ 缓存有效？                   │
         └──────────────┬──────────────┘
              是        │        否
               │        │        │
               ▼        │        ▼
           返回缓存    │    crawl() 爬取
               │        │        │
               └────────┴────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ MD5 去重         │
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ _filter_news()   │ ← 按来源/关键词过滤
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ 分批（3万字/批） │
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ ThreadPoolExecutor│
               │ 并行 AI 分析     │
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ 汇总生成日报     │
               └────────┬────────┘
                        │
                        ▼
               ┌─────────────────┐
               │ send_markdown() │
               └─────────────────┘
```

---

## 6. 配置项

### 6.1 环境变量

| 变量 | 必填 | 说明 | 默认值 |
|------|------|------|--------|
| `WECOM_BOT_ID` | ✅ | 企业微信机器人 ID | - |
| `WECOM_BOT_SECRET` | ✅ | 机器人密钥 | - |
| `AI_API_KEY` | ✅ | MiniMax 密钥 | - |
| `AI_MODEL` | ❌ | 模型名称 | MiniMax-Text-01 |
| `AI_BASE_URL` | ❌ | API 地址 | https://api.minimax.chat/v1 |
| `SCHEDULE_TIMES` | ❌ | 推送时间 | 08:00,12:00,18:00 |
| `NEWS_SOURCES` | ❌ | 自定义新闻源 | 内置 25 个 |

### 6.2 新闻源自定义格式

```bash
# 格式：名称::URL|名称::URL|[disabled]名称::URL
NEWS_SOURCES=东方财富::https://www.eastmoney.com|BBC中文::https://www.bbc.com/zhongwen/simp
```

---

## 7. 性能特性

| 特性 | 说明 |
|------|------|
| 并行爬取 | asyncio.gather 并发所有新闻源 |
| 并行分析 | ThreadPoolExecutor，最多 8 线程 |
| 内容分批 | 每批最多 30000 字符 |
| 新闻去重 | MD5 哈希去重 |
| 缓存机制 | 5 分钟 TTL |
| 日志轮转 | 10MB/文件，保留 5 份 |

---

## 8. 项目结构

```
news_manager/
├── app.py                  # 主程序 + 消息处理 + 定时任务
├── config.py               # 配置管理（环境变量 → dataclass）
├── requirements.txt        # 依赖清单
├── .env.example            # 环境变量示例
│
├── wecom/
│   └── bot.py              # 企业微信长连接机器人（aibot SDK）
│
├── crawler/
│   └── news_crawler.py     # Playwright 爬虫 + NewsItem 数据类
│
├── ai/
│   └── news_analyzer.py    # MiniMax AI 新闻分析器
│
├── utils/
│   └── logger.py           # 日志工具
│
└── logs/                   # 日志目录
```

---

## 10. 定时任务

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

---

## 11. 启动方式

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 安装 Playwright 浏览器
playwright install chromium

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 WECOM_BOT_ID, WECOM_BOT_SECRET, AI_API_KEY

# 4. 启动服务
python app.py
```
