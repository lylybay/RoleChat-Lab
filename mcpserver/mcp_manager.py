#mcp服务管理器
# 从Naga项目复制并简化
import json
import sys
from typing import Dict, Any, Optional
import importlib
from pathlib import Path
 
class MCPManager:
    def __init__(self):
        self.services = {}
        self.tools_cache = {}
        
    def register_service(self, service_name: str, service_instance):
        """注册MCP服务"""
        self.services[service_name] = service_instance
        
    async def call_service(self, service_name: str, task: dict) -> str:
        """调用MCP服务"""
        print(f"调用MCP服务: {service_name}")
        if service_name not in self.services:
            return json.dumps({"status": "error", "message": f"服务不存在: {service_name}"})
        
        try:
            service = self.services[service_name]
            if hasattr(service, 'handle_handoff'):
                result = await service.handle_handoff(task)
                return result
            else:
                return json.dumps({"status": "error", "message": "服务不支持handle_handoff方法"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})