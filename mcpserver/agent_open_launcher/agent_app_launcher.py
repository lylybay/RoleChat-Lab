import json
import subprocess
import platform
 
class AppLauncherAgent:
    def __init__(self):
        self.system = platform.system()
        
    async def handle_handoff(self, task: dict) -> str:
        try:
            tool_name = task.get("tool_name")
            app_name = task.get("app_name")
            
            if tool_name == "launch_app" and app_name:
                # 简化的应用启动
                if self.system == "Windows":
                    subprocess.Popen(["start", app_name], shell=True)
                elif self.system == "Darwin":  # macOS
                    subprocess.Popen(["open", "-a", app_name])
                else:  # Linux
                    subprocess.Popen([app_name])
                    
                return json.dumps({
                    "status": "ok",
                    "message": f"已启动应用: {app_name}",
                    "system": self.system
                }, ensure_ascii=False)
                
            else:
                return json.dumps({"status": "error", "message": "参数错误"})
                
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})