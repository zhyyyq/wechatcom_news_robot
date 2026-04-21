"""企业微信SDK长连接模块"""
import json
import time
import asyncio
import threading
from typing import Callable, Optional, Dict, Any
from dataclasses import dataclass
import websocket

from utils.logger import logger


@dataclass
class WeComBotConfig:
    """企业微信机器人配置"""
    bot_id: str = ""      # Bot ID
    bot_secret: str = ""   # Bot Secret
    timeout: int = 30     # 超时时间(秒)


class WeComBot:
    """企业微信智能机器人(长连接)"""
    
    def __init__(self, config: WeComBotConfig, message_handler: Callable[[Dict], None]):
        self.config = config
        self.message_handler = message_handler
        self.ws = None
        self.running = False
        self.reconnect_interval = 5  # 重连间隔(秒)
        self._send_lock = threading.Lock()
        
    def start(self):
        """启动机器人"""
        if self.running:
            logger.warning("机器人已在运行中")
            return
        
        self.running = True
        self._connect_thread = threading.Thread(target=self._run_connection, daemon=True)
        self._connect_thread.start()
        logger.info("企业微信机器人已启动")
    
    def stop(self):
        """停止机器人"""
        self.running = False
        if self.ws:
            self.ws.close()
        logger.info("企业微信机器人已停止")
    
    def _run_connection(self):
        """运行长连接"""
        while self.running:
            try:
                self._connect()
            except Exception as e:
                logger.error(f"连接异常: {e}")
            
            if self.running:
                logger.info(f"{self.reconnect_interval}秒后尝试重连...")
                time.sleep(self.reconnect_interval)
    
    def _connect(self):
        """建立WebSocket连接"""
        if not self.config.bot_id or not self.config.bot_secret:
            raise ValueError("请配置Bot ID和Secret")
        
        # 获取token
        token = self._get_token()
        if not token:
            raise ValueError("获取访问令牌失败")
        
        # 建立WebSocket连接
        ws_url = f"wss://qyapi.weixin.qq.com/wxwork/callback/bot/{self.config.bot_id}?token={token}"
        
        logger.info(f"正在连接企业微信WebSocket...")
        
        self.ws = websocket.WebSocketApp(
            ws_url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close
        )
        
        self.ws.run_forever(ping_interval=20, ping_timeout=10)
    
    def _get_token(self) -> Optional[str]:
        """获取访问令牌"""
        try:
            import requests
            
            url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken"
            params = {
                "corpid": self.config.bot_id,  # 企业ID
                "corpsecret": self.config.bot_secret  # 应用Secret
            }
            
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if result.get("errcode") == 0:
                return result.get("access_token")
            else:
                logger.error(f"获取token失败: {result}")
                return None
                
        except Exception as e:
            logger.error(f"获取token异常: {e}")
            return None
    
    def _on_open(self, ws):
        """连接打开回调"""
        logger.info("企业微信WebSocket连接已建立")
        self._send_ping()
    
    def _on_message(self, ws, message):
        """收到消息回调"""
        try:
            data = json.loads(message)
            msg_type = data.get("msg_type", "")
            
            logger.debug(f"收到消息: {data}")
            
            if msg_type == "ready":
                logger.info("机器人已就绪")
            elif msg_type == "ping":
                self._send_pong()
            elif msg_type == "push":
                self._handle_push(data)
            elif msg_type == "callback":
                self._handle_callback(data)
            elif msg_type == "event":
                self._handle_event(data)
            else:
                logger.debug(f"未知消息类型: {msg_type}")
                
        except Exception as e:
            logger.error(f"处理消息异常: {e}")
    
    def _on_error(self, ws, error):
        """错误回调"""
        logger.error(f"WebSocket错误: {error}")
    
    def _on_close(self, ws, close_status_code, close_msg):
        """连接关闭回调"""
        logger.info(f"WebSocket连接关闭: {close_status_code} - {close_msg}")
    
    def _send_ping(self):
        """发送Ping"""
        try:
            with self._send_lock:
                if self.ws and self.ws.sock:
                    self.ws.send(json.dumps({"msg_type": "ping"}))
                    logger.debug("发送Ping")
        except Exception as e:
            logger.error(f"发送Ping失败: {e}")
    
    def _send_pong(self):
        """发送Pong"""
        try:
            with self._send_lock:
                if self.ws and self.ws.sock:
                    self.ws.send(json.dumps({"msg_type": "pong"}))
                    logger.debug("发送Pong")
        except Exception as e:
            logger.error(f"发送Pong失败: {e}")
    
    def _handle_push(self, data: Dict):
        """处理推送消息"""
        try:
            push_data = data.get("push", {})
            msg_type = push_data.get("MsgType", "")
            content = push_data.get("Content", "")
            from_user = push_data.get("FromUserName", "unknown")
            msg_id = push_data.get("MsgId", "")
            
            message = {
                "msg_type": msg_type,
                "content": content,
                "from_user": from_user,
                "msg_id": msg_id,
                "raw": data
            }
            
            # 调用消息处理器
            if self.message_handler:
                self.message_handler(message)
                
        except Exception as e:
            logger.error(f"处理推送消息异常: {e}")
    
    def _handle_callback(self, data: Dict):
        """处理回调消息"""
        try:
            callback_data = data.get("callback", {})
            
            message = {
                "msg_type": "callback",
                "event": callback_data.get("Event", ""),
                "event_key": callback_data.get("EventKey", ""),
                "from_user": callback_data.get("FromUserName", "unknown"),
                "raw": data
            }
            
            if self.message_handler:
                self.message_handler(message)
                
        except Exception as e:
            logger.error(f"处理回调消息异常: {e}")
    
    def _handle_event(self, data: Dict):
        """处理事件消息"""
        try:
            event_data = data.get("event", {})
            
            message = {
                "msg_type": "event",
                "event": event_data.get("Event", ""),
                "event_key": event_data.get("EventKey", ""),
                "from_user": event_data.get("FromUserName", "unknown"),
                "raw": data
            }
            
            if self.message_handler:
                self.message_handler(message)
                
        except Exception as e:
            logger.error(f"处理事件消息异常: {e}")
    
    def send_text(self, content: str,mentioned_list: list = None) -> bool:
        """发送文本消息"""
        return self._send_message("text", {"Content": content, "mentioned_list": mentioned_list or []})
    
    def send_markdown(self, content: str) -> bool:
        """发送Markdown消息"""
        return self._send_message("markdown", {"Content": content})
    
    def send_image(self, base64_content: str, md5: str) -> bool:
        """发送图片"""
        return self._send_message("image", {"Base64": base64_content, "MD5": md5})
    
    def send_news(self, articles: list) -> bool:
        """发送图文消息"""
        return self._send_message("news", {"Articles": articles})
    
    def _send_message(self, msg_type: str, content: Dict) -> bool:
        """发送消息"""
        try:
            with self._send_lock:
                if not self.ws or not self.ws.sock:
                    logger.error("WebSocket未连接")
                    return False
                
                message = {
                    "msg_type": msg_type,
                    msg_type: content
                }
                
                self.ws.send(json.dumps(message, ensure_ascii=False))
                logger.info(f"发送消息成功: {msg_type}")
                return True
                
        except Exception as e:
            logger.error(f"发送消息失败: {e}")
            return False


class WeComBotPool:
    """企业微信机器人连接池(用于多机器人场景)"""
    
    def __init__(self):
        self.bots: Dict[str, WeComBot] = {}
    
    def add_bot(self, name: str, config: WeComBotConfig, handler: Callable) -> WeComBot:
        """添加机器人"""
        bot = WeComBot(config, handler)
        self.bots[name] = bot
        return bot
    
    def start_all(self):
        """启动所有机器人"""
        for name, bot in self.bots.items():
            logger.info(f"启动机器人: {name}")
            bot.start()
    
    def stop_all(self):
        """停止所有机器人"""
        for name, bot in self.bots.items():
            logger.info(f"停止机器人: {name}")
            bot.stop()
    
    def get_bot(self, name: str) -> Optional[WeComBot]:
        """获取机器人"""
        return self.bots.get(name)
