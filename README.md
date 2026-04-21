# 新闻助手机器人

基于企业微信SDK长连接模式的新闻助手，可以自动爬取新闻、AI生成日报并推送到企业微信。

## 功能特性

- 🤖 **企业微信长连接**: 使用SDK原生长连接，无需配置公网回调
- 🕷️ **多源爬虫**: 支持36氪、知乎等多个新闻源
- 🤖 **AI日报生成**: 利用AI提取新闻要点，生成简洁日报
- 📤 **微信推送**: 支持长连接和Webhook两种推送方式
- 🔄 **API接口**: 提供RESTful API方便集成

## 项目结构

```
news_manager/
├── app.py              # 主程序入口
├── config.py           # 配置文件
├── crawler/            # 爬虫模块
│   └── news_crawler.py
├── ai/                 # AI分析模块
│   └── news_analyzer.py
├── wecom/              # 企业微信模块
│   ├── bot.py          # SDK长连接机器人
│   ├── receiver.py     # 消息接收(回调模式)
│   └── sender.py       # 消息推送
├── utils/              # 工具模块
│   └── logger.py
├── tests/              # 测试用例
├── requirements.txt    # 依赖
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填写配置：

```bash
cp .env.example .env
```

**推荐使用长连接模式**，只需配置：

```bash
export WECOM_BOT_ID="your_corp_id"
export WECOM_BOT_SECRET="your_bot_secret"
export AI_API_KEY="sk-xxx"
```

### 3. 企业微信配置

#### 方式一：长连接模式 (推荐)

1. 登录[企业微信管理后台](https://work.weixin.qq.com/)
2. 创建自建应用，配置"机器人"能力
3. 获取应用的 `CorpID` 和 `Secret`
4. 将 `CorpID` 填入 `WECOM_BOT_ID`，`Secret` 填入 `WECOM_BOT_SECRET`

长连接模式优势：
- 无需公网IP/域名
- 无需配置回调地址
- 实时双向通信
- 自动重连

#### 方式二：Webhook模式

1. 在企业微信群中添加群机器人
2. 复制Webhook地址到配置

#### 方式三：应用回调模式

1. 需要公网可访问的回调地址
2. 配置 `WECOM_TOKEN` 和 `WECOM_ENCODING_AES_KEY`

### 4. 运行

```bash
python app.py
```

服务启动后监听 `http://0.0.0.0:5000`

## 配置说明

### 企业微信配置

| 配置项 | 说明 | 必需 |
|--------|------|------|
| WECOM_BOT_ID | 企业ID (CorpID) | 长连接模式必需 |
| WECOM_BOT_SECRET | Bot Secret | 长连接模式必需 |
| WECOM_WEBHOOK_URL | 群机器人Webhook | Webhook模式 |
| WECOM_CORP_ID | 企业ID | 应用推送时 |
| WECOM_AGENT_ID | 应用AgentID | 应用推送时 |
| WECOM_SECRET | 应用Secret | 应用推送时 |

### AI配置

| 配置项 | 说明 | 可选值 |
|--------|------|--------|
| AI_PROVIDER | AI提供商 | openai, zhipu, moonshot |
| AI_API_KEY | API密钥 | - |
| AI_MODEL | 模型名称 | gpt-4o-mini, glm-4, moonshot-v1-8k |
| AI_BASE_URL | API地址 | 各平台默认地址 |

## API接口

### 获取每日新闻

```bash
curl http://localhost:5000/api/news/daily
```

### 推送新闻到微信

```bash
curl -X POST http://localhost:5000/api/news/push
```

### 爬取原始新闻

```bash
curl -X POST http://localhost:5000/api/news/crawl
```

### 发送自定义消息

```bash
curl -X POST http://localhost:5000/api/news/send \
  -H "Content-Type: application/json" \
  -d '{"content": "**自定义消息**", "type": "markdown"}'
```

### 健康检查

```bash
curl http://localhost:5000/health
```

## 使用方式

### 触发新闻生成

在企业微信中向机器人发送：
- `新闻`
- `日报`
- `今日资讯`
- `news`

机器人会自动生成并推送新闻日报。

## 支持的新闻源

- 36氪 (https://36kr.com/)
- 知乎热榜 (https://www.zhihu.com/hot)

可在 `config.py` 中添加更多新闻源：

```python
{
    "name": "新闻源名称",
    "url": "https://example.com/news",
    "selector": "div.news-item",
    "title_selector": "h3.title",
    "content_selector": "p.desc"
}
```

## 开发

### 运行测试

```bash
python -m pytest tests/ -v
```

### 日志

日志文件位于 `logs/news_manager.log`

## License

MIT
