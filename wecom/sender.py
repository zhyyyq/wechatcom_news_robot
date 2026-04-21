"""企业微信消息推送模块"""
import requests
from typing import Optional, Union, List
from utils.logger import logger


class WeComSender:
    """企业微信消息推送器"""
    
    def __init__(self, webhook_url: str = None):
        self.webhook_url = webhook_url
    
    def send_text(self, content: str, mentioned_list: List[str] = None) -> bool:
        """发送文本消息"""
        if not self.webhook_url:
            logger.error("未配置企业微信Webhook URL")
            return False
        
        payload = {
            "msgtype": "text",
            "text": {
                "content": content,
                "mentioned_list": mentioned_list or []
            }
        }
        
        return self._send(payload)
    
    def send_markdown(self, content: str) -> bool:
        """发送Markdown消息"""
        if not self.webhook_url:
            logger.error("未配置企业微信Webhook URL")
            return False
        
        # 验证Markdown格式
        if len(content) > 4000:
            content = content[:4000] + "\n\n(内容过长已截断)"
        
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "content": content
            }
        }
        
        return self._send(payload)
    
    def send_news(self, articles: List[dict]) -> bool:
        """发送图文消息"""
        if not self.webhook_url:
            logger.error("未配置企业微信Webhook URL")
            return False
        
        news_articles = []
        for article in articles[:8]:  # 限制8条
            news_articles.append({
                "title": article.get("title", ""),
                "description": article.get("description", ""),
                "url": article.get("url", ""),
                "picurl": article.get("picurl", "")
            })
        
        payload = {
            "msgtype": "news",
            "news": {
                "articles": news_articles
            }
        }
        
        return self._send(payload)
    
    def send_image(self, base64_content: str, md5: str) -> bool:
        """发送图片"""
        if not self.webhook_url:
            logger.error("未配置企业微信Webhook URL")
            return False
        
        payload = {
            "msgtype": "image",
            "image": {
                "base64": base64_content,
                "md5": md5
            }
        }
        
        return self._send(payload)
    
    def _send(self, payload: dict) -> bool:
        """发送请求"""
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10
            )
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info("消息发送成功")
                return True
            else:
                logger.error(f"消息发送失败: {result}")
                return False
                
        except requests.RequestException as e:
            logger.error(f"发送请求失败: {e}")
            return False


class WeComAPISender:
    """企业微信API应用消息发送器"""
    
    def __init__(self, corp_id: str, agent_id: str, secret: str):
        self.corp_id = corp_id
        self.agent_id = agent_id
        self.secret = secret
        self.access_token = None
        self._update_access_token()
    
    def _update_access_token(self):
        """获取access_token"""
        try:
            url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
            params = {
                "corpid": self.corp_id,
                "corpsecret": self.secret
            }
            
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if result.get("errcode") == 0:
                self.access_token = result.get("access_token")
                logger.info("获取access_token成功")
            else:
                logger.error(f"获取access_token失败: {result}")
                
        except requests.RequestException as e:
            logger.error(f"获取access_token请求失败: {e}")
    
    def send_text_to_user(self, user_id: str, content: str) -> bool:
        """发送文本消息给指定用户"""
        return self._send_message(user_id, "text", {"content": content})
    
    def send_text_to_all(self, content: str) -> bool:
        """发送文本消息给所有用户"""
        return self._send_message("@all", "text", {"content": content})
    
    def send_markdown_to_user(self, user_id: str, content: str) -> bool:
        """发送Markdown消息给指定用户"""
        return self._send_message(user_id, "markdown", {"content": content})
    
    def send_markdown_to_all(self, content: str) -> bool:
        """发送Markdown消息给所有用户"""
        return self._send_message("@all", "markdown", {"content": content})
    
    def _send_message(self, user_id: str, msg_type: str, content: dict) -> bool:
        """发送应用消息"""
        if not self.access_token:
            self._update_access_token()
            if not self.access_token:
                return False
        
        try:
            url = "https://qyapi.weixin.qq.com/cgi-bin/message/send"
            params = {"access_token": self.access_token}
            
            payload = {
                "touser": user_id,
                "msgtype": msg_type,
                "agentid": self.agent_id,
                msg_type: content
            }
            
            response = requests.post(url, params=params, json=payload, timeout=10)
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info(f"消息发送成功 to {user_id}")
                return True
            else:
                logger.error(f"消息发送失败: {result}")
                if result.get("errcode") == 40014:
                    self._update_access_token()
                return False
                
        except requests.RequestException as e:
            logger.error(f"发送消息请求失败: {e}")
            return False
