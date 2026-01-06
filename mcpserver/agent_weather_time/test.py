# test_weather_api.py
import asyncio
import aiohttp
import json
 
# 在你的测试脚本中
async def quick_test():
    API_KEY = "72f34d52c6275bc4049754bd997d20dd"
    city = "北京"
    
    url = f'https://restapi.amap.com/v3/weather/weatherInfo?city={city}&key={API_KEY}&extensions=base'
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.json()
            print(json.dumps(data, ensure_ascii=False, indent=2))
 
asyncio.run(quick_test())