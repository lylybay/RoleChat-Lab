# core/character.py
import json
import os
from pathlib import Path

class CharacterManager:
    """角色管理器 - 负责角色的创建、加载、保存和更新"""
    
    def __init__(self):
        self.characters_dir = Path("data/characters")
        self.conversations_dir = Path("data/conversations")
        
        # 确保目录存在
        self.characters_dir.mkdir(parents=True, exist_ok=True)
        self.conversations_dir.mkdir(parents=True, exist_ok=True)
    
    def get_all_characters(self):
        """获取所有角色名称列表"""
        character_files = list(self.characters_dir.glob("*.json"))
        return [f.stem for f in character_files]
    
    def create_character(self, character_data):
        """创建新角色"""
        name = character_data['name']
        
        # 创建完整的角色数据结构
        #！简单json文档示例，后续需要大量精细化
        full_character_data = {
            'name': name,
            'personality': character_data.get('personality', ''),
            'background': character_data.get('background', ''),
            'style': character_data.get('style', ''),
            'created_at': self._get_current_time(),
            'updated_at': self._get_current_time(),
            'conversation_count': 0,
            'memories': [],  # 用于存储重要的对话记忆
            'preferences': {}  # 用于存储用户偏好
        }
        
        # 保存到文件
        self._save_character_file(name, full_character_data)
        
        # 创建对应的对话历史文件夹
        character_conv_dir = self.conversations_dir / name
        character_conv_dir.mkdir(exist_ok=True)
        
        return full_character_data
    
    def load_character(self, name):
        """加载角色数据"""
        character_file = self.characters_dir / f"{name}.json"
        
        if not character_file.exists():
            raise FileNotFoundError(f"角色 '{name}' 不存在")
        
        try:
            with open(character_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"角色文件 '{name}' 格式错误: {e}")
    
    def update_character(self, character_data, old_name=None):
        """更新角色信息"""
        new_name = character_data['name']
        
        # 如果提供了旧名称且与新名称不同，需要重命名
        if old_name and old_name != new_name:
            return self._rename_character(old_name, new_name, character_data)
        
        # 加载现有数据以保留创建时间等信息
        try:
            existing_data = self.load_character(new_name)
        except FileNotFoundError:
            # 如果角色不存在，创建新的
            return self.create_character(character_data)
        
        # 更新数据
        existing_data.update({
            'personality': character_data.get('personality', ''),
            'background': character_data.get('background', ''),
            'style': character_data.get('style', ''),
            'updated_at': self._get_current_time()
        })
        
        # 保存更新后的数据
        self._save_character_file(new_name, existing_data)
        
        return existing_data
    
    def _rename_character(self, old_name, new_name, character_data):
        """重命名角色"""
        try:
            # 加载旧角色数据
            existing_data = self.load_character(old_name)
            
            # 更新数据
            existing_data.update({
                'name': new_name,
                'personality': character_data.get('personality', existing_data.get('personality', '')),
                'background': character_data.get('background', existing_data.get('background', '')),
                'style': character_data.get('style', existing_data.get('style', '')),
                'updated_at': self._get_current_time()
            })
            
            # 保存新角色文件
            self._save_character_file(new_name, existing_data)
            
            # 重命名对话历史文件夹
            old_conv_dir = self.conversations_dir / old_name
            new_conv_dir = self.conversations_dir / new_name
            
            if old_conv_dir.exists():
                import shutil
                shutil.move(str(old_conv_dir), str(new_conv_dir))
            
            # 删除旧角色文件
            old_character_file = self.characters_dir / f"{old_name}.json"
            if old_character_file.exists():
                old_character_file.unlink()
            
            return existing_data
            
        except FileNotFoundError:
            # 如果旧角色不存在，直接创建新角色
            return self.create_character(character_data)
    
    def delete_character(self, name):
        """删除角色"""
        character_file = self.characters_dir / f"{name}.json"
        character_conv_dir = self.conversations_dir / name
        
        # 删除角色文件
        if character_file.exists():
            character_file.unlink()
        
        # 删除对话历史（可选）
        if character_conv_dir.exists():
            import shutil
            shutil.rmtree(character_conv_dir)
    
    def add_memory(self, character_name, memory):
        """为角色添加记忆"""
        character_data = self.load_character(character_name)
        
        if 'memories' not in character_data:
            character_data['memories'] = []
        
        character_data['memories'].append({
            'content': memory,
            'timestamp': self._get_current_time()
        })
        
        # 限制记忆数量（可配置）
        max_memories = 50
        if len(character_data['memories']) > max_memories:
            character_data['memories'] = character_data['memories'][-max_memories:]
        
        self._save_character_file(character_name, character_data)
    
    def get_character_prompt(self, character_data):
        """生成角色的系统提示词"""
        name = character_data['name']
        personality = character_data.get('personality', '')
        background = character_data.get('background', '')
        style = character_data.get('style', '')
        
        prompt_parts = [
            f"你现在要扮演一个名叫{name}的角色。"
        ]
        
        if personality:
            prompt_parts.append(f"性格特征：{personality}")
        
        if background:
            prompt_parts.append(f"背景设定：{background}")
        
        if style:
            prompt_parts.append(f"说话风格：{style}")
        
        # 添加记忆信息（最近的几条）
        if 'memories' in character_data and character_data['memories']:
            recent_memories = character_data['memories'][-5:]  # 最近5条记忆
            memory_text = "\\n".join([m['content'] for m in recent_memories])
            prompt_parts.append(f"最近的对话记忆：{memory_text}")
        
        prompt_parts.extend([
            "请始终保持这个角色的身份，用第一人称回应。",
            "回复要符合角色的性格和说话风格。",
            "如果用户询问你是谁，请介绍你的角色身份，而不是说你是AI助手。"
        ])
        
        return "\\n\\n".join(prompt_parts)
    
    def _save_character_file(self, name, data):
        """保存角色文件"""
        character_file = self.characters_dir / f"{name}.json"
        
        try:
            with open(character_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise IOError(f"无法保存角色文件: {e}")
    
    def _get_current_time(self):
        """获取当前时间字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def create_default_characters(self):
        """创建一些默认角色用于演示"""
        default_characters = [
            {
                'name': '小萌',
                'personality': '活泼开朗，好奇心强，喜欢学习新知识',
                'background': '高中二年级学生，喜欢动漫和游戏，梦想是成为插画师',
                'style': '说话可爱，经常使用"诶""嘛"等语气词，喜欢用颜文字表达情感'
            },
            {
                'name': '智者老王',
                'personality': '沉稳睿智，经验丰富，喜欢分享人生感悟',
                'background': '退休教师，教了30年书，现在喜欢读书养花，偶尔写写诗',
                'style': '说话慢条斯理，喜欢引用古诗词，经常分享生活小哲理'
            }
        ]
        
        for char_data in default_characters:
            if char_data['name'] not in self.get_all_characters():
                self.create_character(char_data)