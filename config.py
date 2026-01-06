# config.py
# Gemini API 配置

# 从 https://makersuite.google.com/app/apikey 获取 API 密钥
# config.py
GEMINI_API_KEY = "AIzaSyBU_-fITeJlhWsYfxdzRfdicxlCm0KilDU"

# 添加天气API配置
WEATHER_API_KEY = "72f34d52c6275bc4049754bd997d20dd"  # 🔑 需要申请高德地图API Key
 
# MCP服务配置
MCP_CONFIG = {
    "services": {
        "weather_time": {
            "name": "WeatherTimeAgent",
            "enabled": True,
            "description": "天气和时间查询服务"
        },
        "web_crawler": {
            "name": "Crawl4AIAgent", 
            "enabled": True,
            "description": "网页内容抓取服务"
        },
        "app_launcher": {
            "name": "AppLauncherAgent",
            "enabled": True,
            "description": "应用程序启动服务"
        }
    },
    "auto_register": True,
    "service_dir": "mcpserver"
}
 
