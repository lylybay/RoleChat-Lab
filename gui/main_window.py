# gui/main_window.py
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from core.character import CharacterManager
from core.chat_engine import ChatEngine

class CharacterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("角色对话助手 - MVP")
        self.root.geometry("800x600")
        
        # 初始化核心组件
        self.character_manager = CharacterManager()
        self.chat_engine = ChatEngine()
        
        # 当前选中的角色
        self.current_character = None
        
        self.setup_ui()
        self.load_characters()
    
    def setup_ui(self):
        """设置用户界面"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 左侧 - 角色选择区域
        left_frame = ttk.Frame(main_frame)
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        ttk.Label(left_frame, text="角色列表", font=("Arial", 12, "bold")).grid(row=0, column=0, pady=(0, 10))
        
        # 角色列表
        self.character_listbox = tk.Listbox(left_frame, height=10, width=20)
        self.character_listbox.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.character_listbox.bind('<<ListboxSelect>>', self.on_character_select)
        
        # 角色操作按钮
        button_frame = ttk.Frame(left_frame)
        button_frame.grid(row=2, column=0, pady=(10, 0), sticky=(tk.W, tk.E))
        
        ttk.Button(button_frame, text="新建角色", command=self.create_character).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="编辑角色", command=self.edit_character).pack(fill=tk.X, pady=2)
        
        # 右侧 - 对话区域
        right_frame = ttk.Frame(main_frame)
        right_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        ttk.Label(right_frame, text="对话区域", font=("Arial", 12, "bold")).grid(row=0, column=0, pady=(0, 10))
        
        # 对话显示区域
        self.chat_display = scrolledtext.ScrolledText(right_frame, height=20, width=50, state=tk.DISABLED)
        self.chat_display.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # 输入区域
        input_frame = ttk.Frame(right_frame)
        input_frame.grid(row=2, column=0, sticky=(tk.W, tk.E))
        
        self.message_entry = tk.Text(input_frame, height=3, width=40)
        self.message_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        self.message_entry.bind('<Control-Return>', lambda e: self.send_message())
        
        ttk.Button(input_frame, text="发送\n(Ctrl+Enter)", command=self.send_message).grid(row=0, column=1)
        
        # 状态栏
        self.status_label = ttk.Label(main_frame, text="请选择或创建一个角色开始对话")
        self.status_label.grid(row=1, column=0, columnspan=2, pady=(10, 0))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)
        left_frame.rowconfigure(1, weight=1)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(1, weight=1)
        input_frame.columnconfigure(0, weight=1)
    
    def load_characters(self):
        """加载角色列表"""
        characters = self.character_manager.get_all_characters()
        self.character_listbox.delete(0, tk.END)
        for char_name in characters:
            self.character_listbox.insert(tk.END, char_name)
    
    def on_character_select(self, event):
        """角色选择事件"""
        selection = self.character_listbox.curselection()
        if selection:
            char_name = self.character_listbox.get(selection[0])
            self.current_character = self.character_manager.load_character(char_name)
            self.chat_engine.set_character(self.current_character)
            self.status_label.config(text=f"当前角色: {char_name}")
            self.load_chat_history()
    
    def create_character(self):
        """创建新角色"""
        dialog = CharacterDialog(self.root, "创建新角色")
        if dialog.result:
            char_data = dialog.result
            self.character_manager.create_character(char_data)
            self.load_characters()
            messagebox.showinfo("成功", f"角色 '{char_data['name']}' 创建成功！")
    
    def edit_character(self):
        """编辑角色"""
        if not self.current_character:
            messagebox.showwarning("警告", "请先选择一个角色")
            return
        
        old_name = self.current_character['name']  # 保存旧名称
        dialog = CharacterDialog(self.root, "编辑角色", self.current_character)
        if dialog.result:
            char_data = dialog.result
            self.character_manager.update_character(char_data, old_name)
            self.current_character = char_data
            self.chat_engine.set_character(self.current_character)
            self.load_characters()  # 重新加载角色列表
            messagebox.showinfo("成功", "角色信息更新成功！")
    
    def load_chat_history(self):
        """加载对话历史"""
        if not self.current_character:
            return
        
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        
        history = self.chat_engine.get_chat_history()
        for entry in history:
            if entry['role'] == 'user':
                self.chat_display.insert(tk.END, f"你: {entry['content']}\n\n")
            else:
                self.chat_display.insert(tk.END, f"{self.current_character['name']}: {entry['content']}\n\n")
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
    
    def send_message(self):
        """发送消息"""
        if not self.current_character:
            messagebox.showwarning("警告", "请先选择一个角色")
            return
        
        message = self.message_entry.get(1.0, tk.END).strip()
        if not message:
            return
        
        # 清空输入框
        self.message_entry.delete(1.0, tk.END)
        
        # 显示用户消息
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"你: {message}\n\n")
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
        
        # 更新状态
        self.status_label.config(text="AI正在思考中...")
        
        # 异步获取AI回复
        def get_response():
            try:
                response = self.chat_engine.send_message(message)
                self.root.after(0, lambda: self.display_ai_response(response))
            except Exception as e:
                self.root.after(0, lambda: self.handle_error(str(e)))
        
        thread = threading.Thread(target=get_response)
        thread.daemon = True
        thread.start()
    
    def display_ai_response(self, response):
        """显示AI回复"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"{self.current_character['name']}: {response}\n\n")
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
        
        self.status_label.config(text=f"当前角色: {self.current_character['name']}")
    
    def handle_error(self, error_msg):
        """处理错误"""
        messagebox.showerror("错误", f"发生错误: {error_msg}")
        self.status_label.config(text=f"当前角色: {self.current_character['name']}")


class CharacterDialog:
    def __init__(self, parent, title, character_data=None):
        self.result = None
        
        # 创建对话框窗口
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x500")
        self.dialog.grab_set()  # 模态对话框
        
        # 创建表单
        self.create_form(character_data)
        
        # 等待对话框关闭
        self.dialog.wait_window()
    
    def create_form(self, character_data=None):
        """创建角色编辑表单"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 角色名称
        ttk.Label(main_frame, text="角色名称:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_entry = ttk.Entry(main_frame, width=30)
        self.name_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # 角色性格
        ttk.Label(main_frame, text="性格特征:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.personality_text = tk.Text(main_frame, height=4, width=30)
        self.personality_text.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # 背景设定
        ttk.Label(main_frame, text="背景设定:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.background_text = tk.Text(main_frame, height=4, width=30)
        self.background_text.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # 说话风格
        ttk.Label(main_frame, text="说话风格:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.style_text = tk.Text(main_frame, height=3, width=30)
        self.style_text.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # 如果是编辑模式，填充现有数据
        if character_data:
            self.name_entry.insert(0, character_data.get('name', ''))
            self.personality_text.insert(1.0, character_data.get('personality', ''))
            self.background_text.insert(1.0, character_data.get('background', ''))
            self.style_text.insert(1.0, character_data.get('style', ''))
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="保存", command=self.save_character).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.cancel).pack(side=tk.LEFT, padx=5)
        
        # 配置网格权重
        main_frame.columnconfigure(1, weight=1)
    
    def save_character(self):
        """保存角色"""
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("警告", "请输入角色名称")
            return
        
        self.result = {
            'name': name,
            'personality': self.personality_text.get(1.0, tk.END).strip(),
            'background': self.background_text.get(1.0, tk.END).strip(),
            'style': self.style_text.get(1.0, tk.END).strip()
        }
        
        self.dialog.destroy()
    
    def cancel(self):
        """取消"""
        self.dialog.destroy()