"""企业微信消息接收模块"""
import hashlib
import time
import xml.etree.ElementTree as ET
from typing import Optional, Dict
from functools import wraps
from flask import request, jsonify, abort

from utils.logger import logger


class WeComReceiver:
    """企业微信消息接收器"""
    
    def __init__(self, token: str = None, encoding_aes_key: str = None):
        self.token = token
        self.encoding_aes_key = encoding_aes_key
    
    def verify_url(self, msg_signature: str, timestamp: str, nonce: str, echostr: str) -> Optional[str]:
        """验证URL有效性"""
        if not self.token:
            logger.error("未配置企业微信Token")
            return None
        
        # 验证签名
        if not self._verify_signature(msg_signature, timestamp, nonce, echostr):
            logger.warning("签名验证失败")
            return None
        
        # 解密echostr
        try:
            decrypted = self._decrypt(echostr)
            return decrypted
        except Exception as e:
            logger.error(f"解密echostr失败: {e}")
            return None
    
    def parse_message(self, msg_signature: str, timestamp: str, nonce: str) -> Optional[Dict]:
        """解析接收到的消息"""
        try:
            xml_content = request.data
            
            # 验证签名
            if self.token and not self._verify_signature(msg_signature, timestamp, nonce, request.data):
                logger.warning("消息签名验证失败")
                return None
            
            # 解析XML
            root = ET.fromstring(xml_content)
            
            msg_type = root.find("MsgType").text
            msg_id = root.find("MsgId").text if root.find("MsgId") is not None else None
            from_user = root.find("FromUserName").text
            create_time = root.find("CreateTime").text
            
            message = {
                "msg_type": msg_type,
                "msg_id": msg_id,
                "from_user": from_user,
                "create_time": create_time
            }
            
            if msg_type == "text":
                message["content"] = root.find("Content").text
            elif msg_type == "event":
                message["event"] = root.find("Event").text
                message["event_key"] = root.find("EventKey").text if root.find("EventKey") is not None else None
            elif msg_type == "image":
                message["pic_url"] = root.find("PicUrl").text
                message["media_id"] = root.find("MediaId").text
            
            logger.info(f"收到消息: {msg_type} from {from_user}")
            return message
            
        except Exception as e:
            logger.error(f"解析消息失败: {e}")
            return None
    
    def _verify_signature(self, signature: str, timestamp: str, nonce: str, encrypt_str: str = "") -> bool:
        """验证签名"""
        if not self.token:
            return True  # 测试环境跳过验证
        
        sort_list = sorted([self.token, timestamp, nonce, encrypt_str])
        sha1 = hashlib.sha1("".join(sort_list).encode()).hexdigest()
        
        return sha1 == signature
    
    def _decrypt(self, encrypt_str: str) -> str:
        """解密内容 (简化版，实际需要使用AES)"""
        import base64
        from Crypto.Cipher import AES
        from Crypto.Util.Padding import unpad
        
        encrypted = base64.b64decode(encrypt_str)
        
        # 使用AES-256-CBC解密
        cipher = AES.new(
            self.encoding_aes_key.encode()[:32].ljust(32, b'\0'),
            AES.MODE_CBC,
            iv=encrypted[:16]
        )
        
        decrypted = unpad(cipher.decrypt(encrypted[16:]), 32)
        
        # 移除随机数、前4字节长度和尾部16字节的APPID
        from Crypto.Util.number import long_to_bytes
        from struct import unpack
        
        content_len = unpack(">I", decrypted[16:20])[0]
        content = decrypted[20:20+content_len]
        
        return content.decode()


def create_wecom_handler(app, config, message_handler):
    """创建企业微信消息处理路由"""
    
    receiver = WeComReceiver(
        token=config.wecom.token if hasattr(config, 'wecom') else None,
        encoding_aes_key=config.wecom.encoding_aes_key if hasattr(config, 'wecom') else None
    )
    
    @app.route("/wecom/callback", methods=["GET", "POST"])
    def wecom_callback():
        """企业微信回调接口"""
        
        if request.method == "GET":
            # URL验证
            msg_signature = request.args.get("msg_signature", "")
            timestamp = request.args.get("timestamp", "")
            nonce = request.args.get("nonce", "")
            echostr = request.args.get("echostr", "")
            
            decrypted = receiver.verify_url(msg_signature, timestamp, nonce, echostr)
            
            if decrypted:
                return decrypted
            else:
                abort(403)
        
        else:
            # 接收消息
            msg_signature = request.args.get("msg_signature", "")
            timestamp = request.args.get("timestamp", "")
            nonce = request.args.get("nonce", "")
            
            message = receiver.parse_message(msg_signature, timestamp, nonce)
            
            if message:
                # 异步处理消息
                message_handler(message)
                return "success"
            else:
                return "failed"
    
    return wecom_callback
