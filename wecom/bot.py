"""企业微信SDK长连接模块 - 使用官方SDK"""
import asyncio
import threading
import concurrent.futures
from typing import Callable, Optional, Dict, Any
from dataclasses import dataclass

from aibot import WSClient, WSClientOptions
from aibot.types import MessageType

from utils.logger import logger


@dataclass
class WeComBotConfig:
    """企业微信机器人配置"""
    bot_id: str = ""
    bot_secret: str = ""
    timeout: int = 30


class WeComBot:
    """企业微信智能机器人(长连接) - 基于官方SDK"""
    
    def __init__(self, config: WeComBotConfig, message_handler: Callable[[Dict], None]):
        self.config = config
        self.message_handler = message_handler
        self._client: Optional[WSClient] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)
    
    def start(self):
        """启动机器人"""
        if self._running:
            logger.warning("机器人已在运行中")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("企业微信机器人已启动")
    
    def stop(self):
        """停止机器人"""
        self._running = False
        if self._client:
            self._client.disconnect()
        self._executor.shutdown(wait=False)
        logger.info("企业微信机器人已停止")
    
    def _run_loop(self):
        """在独立线程中运行事件循环"""
        asyncio.new_event_loop().run_until_complete(self._connect())
    
    async def _connect(self):
        """建立WebSocket连接"""
        if not self.config.bot_id or not self.config.bot_secret:
            logger.error("请配置Bot ID和Secret")
            return
        
        options = WSClientOptions(
            bot_id=self.config.bot_id,
            secret=self.config.bot_secret
        )
        
        self._client = WSClient(options)
        
        # 注册消息处理器
        self._client.on("message", self._on_message)
        self._client.on("message.text", self._on_text_message)
        self._client.on("event", self._on_event)
        self._client.on("event.enter_chat", self._on_enter_chat)
        
        # 连接事件
        self._client.on("connected", lambda: logger.info("WebSocket已连接"))
        self._client.on("authenticated", lambda: logger.info("认证成功"))
        self._client.on("disconnected", lambda r: logger.info(f"连接断开: {r}"))
        self._client.on("error", lambda e: logger.error(f"错误: {e}"))
        
        await self._client.connect()
        
        # 保持运行
        while self._running:
            await asyncio.sleep(1)
    
    def _on_message(self, frame: Dict):
        """通用消息处理"""
        body = frame.get("body", {})
        msg_type = body.get("msgtype", "")
        
        message = {
            "msg_type": msg_type,
            "content": "",
            "from_user": body.get("from", {}).get("userid", ""),
            "chatid": body.get("chatid", ""),
            "chattype": body.get("chattype", ""),
            "frame": frame,
            "raw": frame
        }
        
        if msg_type == MessageType.Text:
            message["content"] = body.get("text", {}).get("content", "")
        elif msg_type == MessageType.Mixed:
            message["content"] = body.get("mixed", {}).get("content", "")
        elif msg_type == MessageType.Voice:
            message["content"] = body.get("voice", {}).get("content", "")
        
        self.message_handler(message)
    
    def _on_text_message(self, frame: Dict):
        """文本消息处理"""
        self._on_message(frame)
    
    def _on_event(self, frame: Dict):
        """通用事件处理"""
        body = frame.get("body", {})
        event = body.get("event", {})
        event_type = event.get("eventtype", "") if isinstance(event, dict) else ""
        
        message = {
            "msg_type": "event",
            "event": event_type,
            "from_user": body.get("from", {}).get("userid", ""),
            "chatid": body.get("chatid", ""),
            "chattype": body.get("chattype", ""),
            "frame": frame,
            "raw": frame
        }
        
        self.message_handler(message)
    
    def _on_enter_chat(self, frame: Dict):
        """用户进入会话事件"""
        self._on_event(frame)
    
    def _send_async(self, coro):
        """在线程中执行异步操作"""
        try:
            loop = asyncio.new_event_loop()
            loop.run_until_complete(coro)
            loop.close()
        except Exception as e:
            logger.error(f"异步发送失败: {e}")
    
    def send_markdown(self, content: str, chatid: str = None) -> bool:
        """发送Markdown消息"""
        if not self._client or not self._client.is_connected:
            logger.error("WebSocket未连接")
            return False
        
        try:
            if chatid:
                self._executor.submit(self._send_async, 
                    self._client.send_message(
                        chatid=chatid,
                        body={
                            "msgtype": "markdown",
                            "markdown": {"content": content}
                        }
                    )
                )
            
            logger.info("发送Markdown消息成功")
            return True
        except Exception as e:
            logger.error(f"发送Markdown消息失败: {e}")
            return False
    
    def send_text(self, content: str, chatid: str = None) -> bool:
        """发送文本消息"""
        if not self._client or not self._client.is_connected:
            logger.error("WebSocket未连接")
            return False
        
        try:
            if chatid:
                self._executor.submit(self._send_async,
                    self._client.send_message(
                        chatid=chatid,
                        body={
                            "msgtype": "text",
                            "text": {"content": content}
                        }
                    )
                )
            
            logger.info("发送文本消息成功")
            return True
        except Exception as e:
            logger.error(f"发送文本消息失败: {e}")
            return False
    
    def send_markdown_to_user(self, user_id: str, content: str) -> bool:
        """发送Markdown消息给指定用户"""
        return self.send_markdown(content, user_id)
    
    @property
    def is_connected(self) -> bool:
        """获取连接状态"""
        return self._client.is_connected if self._client else False
