#服务注册表
# 从Naga项目复制并简化
import json
import os
import importlib
from pathlib import Path
import sys
from typing import Optional, Dict, Any
 
MCP_REGISTRY = {}
 
def load_manifest_file(manifest_path: Path) -> Optional[Dict[str, Any]]:
    """加载manifest文件"""
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        sys.stderr.write(f"加载manifest文件失败 {manifest_path}: {e}\n")
        return None
 
def create_agent_instance(manifest: Dict[str, Any]) -> Optional[Any]:
    """根据manifest创建agent实例"""
    try:
        entry_point = manifest.get('entryPoint', {})
        module_name = entry_point.get('module')
        class_name = entry_point.get('class')
        
        if not module_name or not class_name:
            return None
            
        module = importlib.import_module(module_name)
        agent_class = getattr(module, class_name)
        return agent_class()
    except Exception as e:
        sys.stderr.write(f"创建agent实例失败: {e}\n")
        return None
 
def scan_and_register_mcp_agents(mcp_dir: str = 'mcpserver') -> list:
    """扫描并注册MCP服务"""
    d = Path(mcp_dir)
    registered_agents = []
    
    for manifest_file in d.glob('**/agent-manifest.json'):
        try:
            manifest = load_manifest_file(manifest_file)
            if not manifest:
                continue
                
            agent_name = manifest.get('name')
            if not agent_name:
                continue
                
            agent_instance = create_agent_instance(manifest)
            if agent_instance:
                # 记录manifest路径到实例，便于后续读取服务说明
                try:
                    setattr(agent_instance, '_manifest_path', str(manifest_file))
                except Exception:
                    pass
                # 主名注册
                MCP_REGISTRY[agent_name] = agent_instance
                registered_agents.append(agent_name)
                # displayName 作为别名注册（便于中文名调用）
                display_name = manifest.get('displayName')
                if display_name and display_name != agent_name:
                    MCP_REGISTRY[display_name] = agent_instance
                    registered_agents.append(display_name)
                sys.stderr.write(f"✅ 已注册MCP服务: {agent_name}\n")
                
        except Exception as e:
            sys.stderr.write(f"处理manifest文件失败 {manifest_file}: {e}\n")
            continue
    
    return registered_agents