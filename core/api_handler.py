# core/api_handler.py
import random
import os
import requests
from typing import List, Dict, Optional

from config import GEMINI_API_KEY
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"

# 读取系统代理（如未设置则不使用代理）
_http_proxy = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
_https_proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy") or _http_proxy
PROXIES = {
    "http": _http_proxy,
    "https": _https_proxy,
} if _http_proxy or _https_proxy else None

class APIHandler:
    """API处理器，支持 Gemini 2.5 Flash 模型。
    提供 chat_completion(messages) 方法，调用 Gemini API 生成回复。
    如果 API 不可用或失败，会降级到简单回复。
    """

    def __init__(self, api_key: Optional[str] = GEMINI_API_KEY):
        """初始化 API 处理器。
        
        Args:
            api_key: Gemini API 密钥。
        """
        self.api_key = GEMINI_API_KEY
        self.model = None
        
        if GEMINI_AVAILABLE and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                print("Gemini API 初始化成功")
            except Exception as e:
                print(f"Gemini API 初始化失败: {e}")
                self.model = None
        else:
            if not GEMINI_AVAILABLE:
                print("警告: google-generativeai 库未安装，使用占位回复")
            if not self.api_key:
                print("警告: 未设置 GEMINI_API_KEY，使用占位回复")

    def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """基于消息上下文生成回复。
        
        Args:
            messages: 形如 [{'role': 'system'|'user'|'assistant', 'content': '...'}]
            
        Returns:
            字符串回复
        """
        # 如果 Gemini 可用，尝试调用 API
        if self.model:
            try:
                return self._call_gemini_api(messages)
            except Exception as e:
                print(f"Gemini API 调用失败: {e}")
                # 降级到简单回复
                return self._fallback_response(messages)
        
        # 降级到简单回复
        return self._fallback_response(messages)

    def _call_gemini_api(self, messages: List[Dict[str, str]]) -> str:
        """调用 Gemini API 生成回复。"""
        if not messages:
            raise ValueError("消息列表不能为空")
        
        # 构建完整的对话上下文
        # 第一条消息是系统提示词（角色设定），后续是对话历史
        system_prompt = messages[0].get('content', '') if messages[0].get('role') == 'system' else ''
        
        # 构建对话历史部分
        conversation_parts = []
        for msg in messages[1:]:  # 跳过系统提示词
            role = msg.get('role', '')
            content = msg.get('content', '')
            if role == 'user':
                conversation_parts.append(f"用户: {content}")
            elif role == 'assistant':
                conversation_parts.append(f"助手: {content}")
        
        # 组合完整提示词
        if conversation_parts:
            conversation_text = "\n".join(conversation_parts)
            full_prompt = f"{system_prompt}\n\n对话历史:\n{conversation_text}\n\n请根据以上角色设定和对话历史，以助手的身份给出合适的回复。"
        else:
            full_prompt = f"{system_prompt}\n\n请根据以上角色设定，以助手的身份给出合适的回复。"
        
        # 调用 Gemini API（使用可选代理）
        try:
            resp = requests.post(
                API_URL,
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": full_prompt}]}]},
                proxies=PROXIES,
                timeout=60
            )
        except Exception as e:
            raise Exception(f"无法连接到 Gemini API: {e}")

        if resp.status_code == 200:
            resp_json = resp.json()
            return resp_json["candidates"][0]["content"]["parts"][0]["text"]
        else:
            raise Exception(f"Gemini API 调用失败: {resp.status_code}, {resp.text}")


    def _fallback_response(self, messages: List[Dict[str, str]]) -> str:
        """降级回复：基于最后一条用户消息的简单回复。"""
        """目前应该已弃用"""
        # 找到最近一条用户消息
        last_user = None
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                last_user = msg.get('content', '')
                break
        
        if not last_user:
            return "你好，我在这里！可以和我聊聊吗？"

        fillers = [
            "好的，我明白了。",
            "让我想想……",
            "听起来很有意思。",
            "收到你的消息了。",
            "有道理！",
        ]
        prefix = random.choice(fillers)
        return f"{prefix} {last_user}"

 
