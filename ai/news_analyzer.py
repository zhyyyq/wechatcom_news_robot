"""AI新闻分析模块 - MiniMax版本"""
from typing import List, Optional
from openai import OpenAI

from utils.logger import logger
from crawler.news_crawler import NewsItem

SYSTEM_PROMPT = """你是一个专业的新闻编辑，负责从新闻列表中提取关键信息，生成简洁的新闻日报。

请严格按照以下格式输出新闻摘要（不要输出任何思考过程）：

📰 今日新闻日报
━━━━━━━━━━━━━━━━━━

【科技/商业/社会/其他】新闻标题
• 要点1：简要说明
• 要点2：简要说明

📌 总结：整体趋势或影响

要求：
1. 只选取最重要的5-8条新闻
2. 每条新闻突出2-3个核心要点
3. 语言简洁专业，适合企业传播
4. 按重要性排序
5. 如果新闻数量少于3条，说明"今日新闻较少"
6. 要指出消息出处（如来源媒体或机构或网站）
7. 不要输出任何思考过程、think标签或内心独白
"""


class NewsAnalyzer:
    """MiniMax AI新闻分析器"""
    
    SYSTEM_PROMPT = SYSTEM_PROMPT

    def __init__(self, api_key: str, model: str = "MiniMax-Text-01",
                 base_url: str = "https://api.minimax.chat/v1",
                 temperature: float = 0.7):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60
        )
        self.model = model
        self.temperature = temperature
    
    def analyze_news(self, news_content: str, user_prompt: str = "") -> str:
        """分析新闻内容，生成日报"""
        if not news_content or news_content == "今日暂无新闻更新。":
            return "📰 今日新闻日报\n\n暂无新闻更新，请稍后重试。"
        
        try:
            logger.info("开始调用MiniMax AI分析新闻...")
            
            messages = [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": f"以下为最新的新闻列表：\n\n{news_content}"}
            ]
            if user_prompt:
                messages.append({"role": "user", "content": f"完成用户的需求：{user_prompt}"})

            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature
            )

            result = response.choices[0].message.content
            if "</think>" in result:
                result = result.split("</think>", 1)[1]
            logger.info("MiniMax AI新闻分析完成")
            return result
            
        except Exception as e:
            logger.error(f"MiniMax AI分析失败: {e}")
            return f"📰 今日新闻日报\n\n⚠️ AI分析服务暂时不可用，原始新闻如下：\n\n{news_content[:1500]}..."
    
    def analyze_news_items(self, news_list: List[NewsItem]) -> str:
        """直接分析新闻对象列表"""
        from crawler.news_crawler import NewsSummarizer
        
        news_content = NewsSummarizer.format_news_for_ai(news_list)
        return self.analyze_news(news_content)


def create_analyzer(config) -> Optional[NewsAnalyzer]:
    """根据配置创建分析器"""
    if not config.api_key:
        logger.warning("未配置AI API Key")
        return None
    return NewsAnalyzer(
        api_key=config.api_key,
        model=config.model,
        base_url=config.base_url,
        temperature=config.temperature
    )
