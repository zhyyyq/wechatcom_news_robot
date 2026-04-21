"""AI新闻分析模块"""
import json
from typing import Optional, List
from openai import OpenAI

from utils.logger import logger
from crawler.news_crawler import NewsItem


class NewsAnalyzer:
    """AI新闻分析器"""
    
    SYSTEM_PROMPT = """你是一个专业的新闻编辑，负责从新闻列表中提取关键信息，生成简洁的新闻日报。

请按照以下格式输出新闻摘要：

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
"""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini", 
                 base_url: str = "https://api.openai.com/v1",
                 temperature: float = 0.7):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60
        )
        self.model = model
        self.temperature = temperature
    
    def analyze_news(self, news_content: str) -> str:
        """分析新闻内容，生成日报"""
        if not news_content or news_content == "今日暂无新闻更新。":
            return "📰 今日新闻日报\n\n暂无新闻更新，请稍后重试。"
        
        try:
            logger.info("开始调用AI分析新闻...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"请分析以下新闻列表，生成今日新闻日报：\n\n{news_content}"}
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            # drop think
            result = response.choices[0].message.content
            logger.info("AI分析完成" + result)
            result = result[result.find("</think>") + len("</think>"):] if "</think>" in result else result
            logger.info("AI新闻分析完成")
            return result
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            return f"📰 今日新闻日报\n\n⚠️ AI分析服务暂时不可用，原始新闻如下：\n\n{news_content[:1500]}..."
    
    def analyze_news_items(self, news_list: List[NewsItem]) -> str:
        """直接分析新闻对象列表"""
        from crawler.news_crawler import NewsSummarizer
        
        news_content = NewsSummarizer.format_news_for_ai(news_list)
        return self.analyze_news(news_content)


class ZhipuAnalyzer:
    """智谱AI新闻分析器"""
    
    SYSTEM_PROMPT = """你是一个专业的新闻编辑，负责从新闻列表中提取关键信息，生成简洁的新闻日报。

请按照以下格式输出新闻摘要：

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
"""
    
    def __init__(self, api_key: str, model: str = "glm-4", 
                 base_url: str = "https://open.bigmodel.cn/api/paas/v4",
                 temperature: float = 0.7):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60
        )
        self.model = model
        self.temperature = temperature
    
    def analyze_news(self, news_content: str) -> str:
        """分析新闻内容，生成日报"""
        if not news_content or news_content == "今日暂无新闻更新。":
            return "📰 今日新闻日报\n\n暂无新闻更新，请稍后重试。"
        
        try:
            logger.info("开始调用智谱AI分析新闻...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"请分析以下新闻列表，生成今日新闻日报：\n\n{news_content}"}
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            
            result = response.choices[0].message.content
            logger.info("智谱AI新闻分析完成")
            return result
            
        except Exception as e:
            logger.error(f"智谱AI分析失败: {e}")
            return f"📰 今日新闻日报\n\n⚠️ AI分析服务暂时不可用，原始新闻如下：\n\n{news_content[:1500]}..."
    
    def analyze_news_items(self, news_list: List[NewsItem]) -> str:
        """直接分析新闻对象列表"""
        from crawler.news_crawler import NewsSummarizer
        
        news_content = NewsSummarizer.format_news_for_ai(news_list)
        return self.analyze_news(news_content)


class MoonshotAnalyzer:
    """月之暗面Kimi新闻分析器"""
    
    SYSTEM_PROMPT = """你是一个专业的新闻编辑，负责从新闻列表中提取关键信息，生成简洁的新闻日报。

请按照以下格式输出新闻摘要：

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
"""
    
    def __init__(self, api_key: str, model: str = "moonshot-v1-8k",
                 base_url: str = "https://api.moonshot.cn/v1",
                 temperature: float = 0.7):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=60
        )
        self.model = model
        self.temperature = temperature
    
    def analyze_news(self, news_content: str) -> str:
        """分析新闻内容，生成日报"""
        if not news_content or news_content == "今日暂无新闻更新。":
            return "📰 今日新闻日报\n\n暂无新闻更新，请稍后重试。"
        
        try:
            logger.info("开始调用月之暗面AI分析新闻...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"请分析以下新闻列表，生成今日新闻日报：\n\n{news_content}"}
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            
            result = response.choices[0].message.content
            logger.info("月之暗面AI新闻分析完成")
            return result
            
        except Exception as e:
            logger.error(f"月之暗面AI分析失败: {e}")
            return f"📰 今日新闻日报\n\n⚠️ AI分析服务暂时不可用，原始新闻如下：\n\n{news_content[:1500]}..."
    
    def analyze_news_items(self, news_list: List[NewsItem]) -> str:
        """直接分析新闻对象列表"""
        from crawler.news_crawler import NewsSummarizer
        
        news_content = NewsSummarizer.format_news_for_ai(news_list)
        return self.analyze_news(news_content)


def create_analyzer(config) -> NewsAnalyzer:
    """根据配置创建分析器"""
    provider = config.provider.lower()
    
    if provider == "zhipu":
        return ZhipuAnalyzer(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature
        )
    elif provider == "moonshot":
        return MoonshotAnalyzer(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature
        )
    elif provider == "minimax":
        return MiniMaxAnalyzer(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature
        )
    else:
        return NewsAnalyzer(
            api_key=config.api_key,
            model=config.model,
            base_url=config.base_url,
            temperature=config.temperature
        )


class MiniMaxAnalyzer:
    """MiniMax AI新闻分析器"""
    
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
6. 不要输出任何思考过程、think标签或内心独白
"""
    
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
    
    def analyze_news(self, news_content: str) -> str:
        """分析新闻内容，生成日报"""
        if not news_content or news_content == "今日暂无新闻更新。":
            return "📰 今日新闻日报\n\n暂无新闻更新，请稍后重试。"
        
        try:
            logger.info("开始调用MiniMax AI分析新闻...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": f"请分析以下新闻列表，生成今日新闻日报：\n\n{news_content}"}
                ],
                temperature=self.temperature,
                max_tokens=2000
            )
            
            result = response.choices[0].message.content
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
