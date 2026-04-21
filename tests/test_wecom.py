"""企业微信模块测试"""
import unittest
from unittest.mock import Mock, patch
from wecom.sender import WeComSender, WeComAPISender


class TestWeComSender(unittest.TestCase):
    """测试企业微信推送"""
    
    def test_sender_init(self):
        """测试发送器初始化"""
        sender = WeComSender("https://test.webhook.url")
        self.assertEqual(sender.webhook_url, "https://test.webhook.url")
    
    def test_sender_no_url(self):
        """测试无URL时发送"""
        sender = WeComSender()
        result = sender.send_text("测试消息")
        self.assertFalse(result)
    
    @patch("requests.post")
    def test_send_text_success(self, mock_post):
        """测试发送文本成功"""
        mock_response = Mock()
        mock_response.json.return_value = {"errcode": 0, "errmsg": "ok"}
        mock_post.return_value = mock_response
        
        sender = WeComSender("https://test.webhook.url")
        result = sender.send_text("测试消息")
        
        self.assertTrue(result)
        mock_post.assert_called_once()
    
    @patch("requests.post")
    def test_send_text_failure(self, mock_post):
        """测试发送文本失败"""
        mock_response = Mock()
        mock_response.json.return_value = {"errcode": 40001, "errmsg": "invalid credential"}
        mock_post.return_value = mock_response
        
        sender = WeComSender("https://test.webhook.url")
        result = sender.send_text("测试消息")
        
        self.assertFalse(result)
    
    @patch("requests.post")
    def test_send_markdown(self, mock_post):
        """测试发送Markdown"""
        mock_response = Mock()
        mock_response.json.return_value = {"errcode": 0, "errmsg": "ok"}
        mock_post.return_value = mock_response
        
        sender = WeComSender("https://test.webhook.url")
        markdown_content = "**粗体** and *斜体*"
        result = sender.send_markdown(markdown_content)
        
        self.assertTrue(result)
        
        # 验证payload
        call_args = mock_post.call_args
        payload = call_args.kwargs["json"]
        self.assertEqual(payload["msgtype"], "markdown")
        self.assertEqual(payload["markdown"]["content"], markdown_content)
    
    @patch("requests.post")
    def test_send_markdown_truncate(self, mock_post):
        """测试Markdown内容截断"""
        mock_response = Mock()
        mock_response.json.return_value = {"errcode": 0, "errmsg": "ok"}
        mock_post.return_value = mock_response
        
        sender = WeComSender("https://test.webhook.url")
        long_content = "A" * 5000
        result = sender.send_markdown(long_content)
        
        self.assertTrue(result)
        
        # 验证被截断
        call_args = mock_post.call_args
        payload = call_args.kwargs["json"]
        self.assertLessEqual(len(payload["markdown"]["content"]), 4000 + 50)


class TestWeComAPISender(unittest.TestCase):
    """测试企业微信API发送"""
    
    @patch("requests.get")
    def test_get_access_token(self, mock_get):
        """测试获取access_token"""
        mock_response = Mock()
        mock_response.json.return_value = {
            "errcode": 0,
            "errmsg": "ok",
            "access_token": "test_token"
        }
        mock_get.return_value = mock_response
        
        sender = WeComAPISender("corp_id", "agent_id", "secret")
        
        self.assertEqual(sender.access_token, "test_token")
        mock_get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
