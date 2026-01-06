import json
import requests
from bs4 import BeautifulSoup
 
class Crawl4AIAgent:
    def __init__(self):
        pass
        
    async def handle_handoff(self, task: dict) -> str:
        try:
            tool_name = task.get("tool_name")
            url = task.get("url")
            
            if tool_name == "crawl_webpage" and url:
                # 简化的网页抓取
                response = requests.get(url, timeout=10)
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 提取标题和正文
                title = soup.find('title').get_text() if soup.find('title') else "无标题"
                paragraphs = [p.get_text().strip() for p in soup.find_all('p')[:5]]
                
                return json.dumps({
                    "status": "ok",
                    "title": title,
                    "content": "\n".join(paragraphs),
                    "url": url
                }, ensure_ascii=False)
                
            else:
                return json.dumps({"status": "error", "message": "参数错误"})
                
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})