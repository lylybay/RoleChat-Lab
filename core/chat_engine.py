# core/chat_engine.py
import json
import os
from pathlib import Path
from core.api_handler import APIHandler
from core.character import CharacterManager
from mcpserver.mcp_registry import scan_and_register_mcp_agents, MCP_REGISTRY
from mcpserver.mcp_manager import MCPManager
import re
import asyncio
from typing import List, Dict, Any

class ChatEngine:
    """对话引擎 - 负责管理对话流程和历史记录"""
    
    def __init__(self, api_key=None):
        self.api_handler = APIHandler(api_key)
        self.character_manager = CharacterManager()
        
        self.current_character = None
        self.chat_history = []  # 当前会话的对话历史
        self.conversations_dir = Path("data/conversations")
        
        # 对话历史管理配置
        self.max_history_length = 20  # 最大历史记录条数
        self.max_tokens_per_request = 3000  # 单次请求最大token数
        # 初始化MCP服务
        self.mcp_manager = MCPManager()
        self._init_mcp_services()
    
    def set_character(self, character_data):
        """设置当前对话角色"""
        self.current_character = character_data
        self.load_chat_history()
    

    
    
    def _get_recent_history(self):
        """获取最近的对话历史，避免超出token限制"""
        # 简单策略：取最近的N条对话
        max_pairs = 8  # 最多8轮对话（16条消息）
        recent_messages = []
        
        # 从后往前遍历，确保用户和助手的对话配对
        i = len(self.chat_history) - 1
        pair_count = 0
        
        while i >= 0 and pair_count < max_pairs:
            current_msg = self.chat_history[i]
            recent_messages.insert(0, {
                'role': current_msg['role'],
                'content': current_msg['content']
            })
            
            # 如果是用户消息，说明完成了一轮对话
            if current_msg['role'] == 'user':
                pair_count += 1
            
            i -= 1
        
        return recent_messages
    
    def get_chat_history(self):
        """获取完整对话历史"""
        return self.chat_history.copy()
    
    def clear_chat_history(self):
        """清空对话历史"""
        self.chat_history = []
        if self.current_character:
            self.save_chat_history()
    
    def load_chat_history(self):
        """从文件加载对话历史"""
        if not self.current_character:
            self.chat_history = []
            return
        
        character_name = self.current_character['name']
        history_file = self.conversations_dir / character_name / "current_session.json"
        
        try:
            if history_file.exists():
                with open(history_file, 'r', encoding='utf-8') as f:
                    self.chat_history = json.load(f)
            else:
                self.chat_history = []
        except Exception as e:
            print(f"加载对话历史失败: {e}")
            self.chat_history = []
    
    def save_chat_history(self):
        """保存对话历史到文件"""
        if not self.current_character or not self.chat_history:
            return
        
        character_name = self.current_character['name']
        character_conv_dir = self.conversations_dir / character_name
        character_conv_dir.mkdir(parents=True, exist_ok=True)
        
        history_file = character_conv_dir / "current_session.json"
        
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(self.chat_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存对话历史失败: {e}")
    
    def start_new_session(self):
        """开始新的对话会话"""
        if not self.current_character:
            return
        
        # 如果当前有对话历史，先备份
        if self.chat_history:
            self._backup_current_session()
        
        # 清空当前对话历史
        self.chat_history = []
        self.save_chat_history()
    
    def _backup_current_session(self):
        """备份当前会话"""
        if not self.current_character or not self.chat_history:
            return
        
        character_name = self.current_character['name']
        character_conv_dir = self.conversations_dir / character_name
        
        # 生成备份文件名
        timestamp = self._get_current_time().replace(':', '-').replace(' ', '_')
        backup_file = character_conv_dir / f"session_{timestamp}.json"
        
        try:
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'character': self.current_character['name'],
                    'session_start': self.chat_history[0]['timestamp'] if self.chat_history else timestamp,
                    'session_end': timestamp,
                    'messages': self.chat_history
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"备份会话失败: {e}")
    
    def _update_character_memory(self, user_message, ai_response):
        """根据对话内容更新角色记忆（简单策略示例）"""
        #此处需要大幅更新
        try:
            if not self.current_character:
                return
            memory_triggers = ["记住", "偏好", "喜欢", "不喜欢", "重要", "以后"]
            combined_text = f"用户：{user_message}\nAI：{ai_response}"
            if any(keyword in combined_text for keyword in memory_triggers):
                summary = combined_text[:120]
                self.character_manager.add_memory(self.current_character['name'], summary)
        except Exception as e:
            # 记忆更新失败不应影响主流程
            print(f"更新角色记忆失败: {e}")
    
    def _get_current_time(self):
        """获取当前时间字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _init_mcp_services(self):
        """初始化MCP服务"""
        # 扫描并注册服务
        registered_agents = scan_and_register_mcp_agents()
        
        # 注册到管理器
        for agent_name in registered_agents:
            if agent_name in MCP_REGISTRY:
                self.mcp_manager.register_service(agent_name, MCP_REGISTRY[agent_name])
    
    def _format_services_for_prompt(self) -> str:
        """格式化服务信息为prompt"""
        services_info = []
        
        for service_name, service_instance in self.mcp_manager.services.items():
            # 优先从实例属性获取manifest路径
            manifest_path = getattr(service_instance, '_manifest_path', None)
            if not manifest_path:
                # 回退（尽量根据模块位置推断）
                try:
                    module_path = service_instance.__class__.__module__.replace('.', os.sep)
                    candidate_dir = os.path.join(*module_path.split(os.sep)[:-1])
                    # 尝试两种常见命名
                    candidates = [
                        os.path.join(candidate_dir, 'agent-manifest.json'),
                        os.path.join(candidate_dir, 'agent_manifest.json'),
                        os.path.join('mcpserver', service_name, 'agent-manifest.json'),
                        os.path.join('mcpserver', service_name, 'agent_manifest.json'),
                    ]
                    manifest_path = next((p for p in candidates if os.path.exists(p)), None)
                except Exception:
                    manifest_path = None
            try:
                if not manifest_path:
                    continue
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                    
                display_name = manifest.get('displayName', service_name)
                description = manifest.get('description', '')
                commands = manifest.get('capabilities', {}).get('invocationCommands', [])
                
                service_desc = f"- {display_name}: {description}\n"
                
                # 添加工具调用格式
                for cmd in commands:
                    tool_name = cmd.get('command', '')
                    tool_desc = cmd.get('description', '')
                    example = cmd.get('example', '')
                    
                    service_desc += f"  {tool_name}: {tool_desc}\n"
                    
                    # 解析示例调用格式
                    if example:
                        try:
                            example_data = json.loads(example)
                            service_desc += f"    调用格式: {json.dumps(example_data, ensure_ascii=False)}\n"
                        except Exception:
                            pass
                
                services_info.append(service_desc)
                
            except Exception:
                continue
                
        return "\n".join(services_info) if services_info else "暂无可用服务"
    

    def _build_conversation_context(self):
        """构建对话上下文 - 集成MCP服务信息"""
        messages = []
        
        # 1. 基础角色设定
        system_prompt = self.character_manager.get_character_prompt(self.current_character)
        
        # 2. 添加MCP服务信息
        services_text = self._format_services_for_prompt()
        
        # 3. 组合完整的system prompt
        full_system_prompt = f"""{system_prompt}
        

    
    【可用工具与服务】
    你可以使用以下工具来帮助用户：
    
    {services_text}
    
    【工具调用规则】
    当用户需要使用这些功能时，请在回答前先以JSON格式调用工具：
    {{
    "agentType": "mcp",
    "service_name": "服务名称",
    "tool_name": "工具名称",
    "参数名": "参数值"
    }}
    
    重要说明：
    1. 只有在需要获取实时数据（如天气、时间）或执行特定操作时才调用工具
    2. 收到工具结果后，必须根据结果中的具体数据来回答用户问题
    3. 对于天气查询，要显示具体的温度、天气状况、湿度、风向等信息
    4. 对于时间查询，要显示具体的当前时间
    5. 不要忽略工具返回的任何有用信息，要完整地呈现给用户"""
        
        messages.append({
            'role': 'system',
            'content': full_system_prompt
        })
        
        # 4. 添加对话历史
        recent_history = self._get_recent_history()
        messages.extend(recent_history)
        print(full_system_prompt)
        
        return messages

    def send_message(self, user_message):
        """发送用户消息并获取AI回复 - 智能MCP集成版本"""
        if not self.current_character:
            raise ValueError("请先设置对话角色")
        
        # 使用异步处理
        import asyncio
        try:
            # 检查是否已有事件循环
            try:
                loop = asyncio.get_running_loop()
                # 有运行中的事件循环，需要在线程中运行
                import concurrent.futures
                
                def run_async():
                    return asyncio.run(self._process_message_with_tools(user_message))
                
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(run_async)
                    return future.result(timeout=30)  # 30秒超时
                    
            except RuntimeError:
                # 没有运行中的事件循环，直接运行
                return asyncio.run(self._process_message_with_tools(user_message))
                
        except Exception as e:
            print(f"❌ 异步调用失败: {e}")
            import traceback
            traceback.print_exc()
            raise e
    
    async def _process_message_with_tools(self, user_message: str) -> str:
        """异步处理消息，支持工具调用"""
        
        # 1. 构建包含工具信息的对话上下文
        messages = self._build_conversation_context()
        messages.append({'role': 'user', 'content': user_message})
        
        print("🤖 正在调用LLM...")
        
        # 2. 第一次LLM调用
        ai_response = await self.call_llm(messages)
        print(f"📝 LLM原始回复: {ai_response[:200]}...")
        
        # 3. 检测工具调用
        tool_calls = self._extract_tool_calls(ai_response)
        
        if tool_calls:
            print(f"🔧 检测到 {len(tool_calls)} 个工具调用，开始执行...")
            
            # 4. 执行所有工具调用
            tool_results = []
            for i, tool_call in enumerate(tool_calls):
                print(f"⚙️ 执行第 {i+1} 个工具调用: {tool_call}")
                
                service_name = tool_call.get('service_name')
                if not service_name:
                    print(f"❌ 工具调用缺少service_name")
                    continue
                
                # 构建任务参数
                task = {
                    k: v for k, v in tool_call.items() 
                    if k not in ['agentType', 'service_name']
                }
                
                try:
                    print(f"📡 调用服务 {service_name}，参数: {task}")
                    result = await self.mcp_manager.call_service(service_name, task)
                    print(f"✅ 工具执行成功: {result[:100]}...")
                    tool_results.append(result)
                except Exception as e:
                    error_msg = f"工具调用失败: {str(e)}"
                    print(f"❌ {error_msg}")
                    tool_results.append(error_msg)
            
            # 5. 如果有工具结果，带着结果再次调用LLM
            if tool_results:
                print("🔄 将工具结果返回给LLM进行最终处理...")
                print(f"📊 工具结果详情: {tool_results}")
                print(f"📊 工具结果类型: {[type(r) for r in tool_results]}")
                
                # 构建包含工具结果的新对话
                messages.append({'role': 'assistant', 'content': ai_response})
                print(f"📝 已添加助手回复到消息列表，当前消息数: {len(messages)}")
                
                # 格式化工具结果，让LLM更容易理解
                formatted_results = []
                for i, result in enumerate(tool_results):
                    print(f"🔍 处理第 {i+1} 个工具结果: {result}")
                    try:
                        # 尝试解析JSON结果
                        if isinstance(result, str):
                            result_data = json.loads(result)
                            print(f"✅ JSON解析成功: {result_data}")
                        else:
                            result_data = result
                            print(f"✅ 直接使用结果: {result_data}")
                        
                        # 格式化结果
                        if result_data.get('status') == 'ok':
                            if 'weather' in result_data:
                                # 天气数据
                                weather = result_data['weather']
                                formatted_result = f"天气查询结果：\n"
                                formatted_result += f"城市：{result_data.get('city', '未知')}\n"
                                formatted_result += f"温度：{weather.get('temperature', '未知')}\n"
                                formatted_result += f"天气：{weather.get('weather', '未知')}\n"
                                formatted_result += f"湿度：{weather.get('humidity', '未知')}\n"
                                formatted_result += f"风向：{weather.get('wind_direction', '未知')}\n"
                                formatted_result += f"风力：{weather.get('wind_power', '未知')}\n"
                                formatted_result += f"更新时间：{weather.get('report_time', '未知')}"
                            elif 'data' in result_data and 'time' in result_data['data']:
                                # 时间数据
                                time_data = result_data['data']
                                formatted_result = f"时间查询结果：\n"
                                formatted_result += f"当前时间：{time_data.get('time', '未知')}\n"
                                formatted_result += f"城市：{time_data.get('city', '未知')}"
                            else:
                                formatted_result = f"工具执行结果：{json.dumps(result_data, ensure_ascii=False, indent=2)}"
                        else:
                            # 错误结果
                            formatted_result = f"工具执行失败：{result_data.get('message', '未知错误')}"
                        
                        formatted_results.append(formatted_result)
                        print(f"✅ 格式化结果 {i+1}: {formatted_result}")
                    except Exception as e:
                        error_msg = f"工具结果解析失败：{result}"
                        formatted_results.append(error_msg)
                        print(f"❌ {error_msg}, 错误: {e}")
                
                print(f"📋 所有格式化结果: {formatted_results}")
                
                final_system_message = f"以下是工具执行的结果，请根据这些信息用自然、友好的语言回答用户的问题：\n\n" + "\n\n".join(formatted_results) + "\n\n请确保在回答中包含所有相关的具体数据（如温度、天气状况、时间等）。"
                
                # 使用user角色传递工具结果，这样LLM更容易理解
                messages.append({
                    'role': 'user', 
                    'content': f"我已经为你查询了相关信息，以下是查询结果。请根据这些具体数据来回答我的问题，不要重复工具调用：\n\n{final_system_message}"
                })
                
                print(f"📤 发送给LLM的最终系统消息: {final_system_message[:300]}...")
                print(f"📤 发送给LLM的消息总数: {len(messages)}")
                
                final_response = await self.call_llm(messages)
                print(f"🎯 最终回复: {final_response[:200]}...")
                
                # 6. 更新对话历史
                self._update_chat_history(user_message, final_response)
                return final_response
        
        print("ℹ️ 未检测到工具调用，返回原始回复")
        
        # 7. 无工具调用，更新历史并返回
        self._update_chat_history(user_message, ai_response)
        return ai_response
 
    def _update_chat_history(self, user_message: str, ai_response: str):
        """更新对话历史"""
        self.chat_history.append({
            'role': 'user',
            'content': user_message,
            'timestamp': self._get_current_time()
        })
        self.chat_history.append({
            'role': 'assistant',
            'content': ai_response,
            'timestamp': self._get_current_time()
        })
        self.save_chat_history()
        self._update_character_memory(user_message, ai_response)
 
    def _extract_tool_calls(self, text: str) -> List[Dict]:
        """从文本中提取工具调用"""
        import json
        import re
        
        tool_calls = []
        
        # 匹配JSON格式的工具调用
        json_pattern = r'\{[^}]*"agentType"\s*:\s*"mcp"[^}]*\}'
        matches = re.findall(json_pattern, text, re.DOTALL)
        
        print(f"🔍 在文本中找到 {len(matches)} 个潜在的工具调用")
        
        for i, match in enumerate(matches):
            try:
                # 清理并解析JSON
                clean_match = match.strip()
                tool_call = json.loads(clean_match)
                
                if tool_call.get('agentType') == 'mcp':
                    tool_calls.append(tool_call)
                    print(f"✅ 解析成功第 {i+1} 个工具调用: {tool_call}")
                else:
                    print(f"⚠️ 第 {i+1} 个JSON不是MCP类型")
                    
            except json.JSONDecodeError as e:
                print(f"❌ 第 {i+1} 个JSON解析失败: {e}")
                print(f"原始内容: {match}")
                continue
        
        # 也检查代码块中的JSON
        code_block_pattern = r"```(?:json)?\s*([\s\S]*?)```"
        code_blocks = re.findall(code_block_pattern, text, re.DOTALL)
        
        for block in code_blocks:
            inner_matches = re.findall(json_pattern, block, re.DOTALL)
            for match in inner_matches:
                try:
                    tool_call = json.loads(match.strip())
                    if tool_call.get('agentType') == 'mcp' and tool_call not in tool_calls:
                        tool_calls.append(tool_call)
                        print(f"✅ 从代码块解析工具调用: {tool_call}")
                except:
                    continue
        
        print(f"🎯 总共提取到 {len(tool_calls)} 个有效工具调用")
        return tool_calls
    
    async def call_llm(self, messages: List[Dict[str, str]]) -> str:
        """异步调用LLM API"""
        return await asyncio.to_thread(self.api_handler.chat_completion, messages)