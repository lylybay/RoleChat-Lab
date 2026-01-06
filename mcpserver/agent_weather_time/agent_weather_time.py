import json
import aiohttp
import requests
import re
from datetime import datetime
import sys
import os
 
class WeatherTimeTool:
    """天气和时间工具类"""
    def __init__(self):
        self._local_ip = None
        self._local_city = None
        self._get_local_ip_and_city()
        
        # 从配置文件读取API Key
        self.weather_api_key = self._load_weather_api_key()
        
    def _load_weather_api_key(self):
        """从配置文件加载天气API Key"""
        try:
            import config
            return getattr(config, 'WEATHER_API_KEY', None)
        except ImportError:
            print("⚠️ 警告：未找到天气API Key配置")
            return None
 
    def _get_local_ip_and_city(self):
        """同步获取本地IP和城市"""
        try:
            resp = requests.get("https://myip.ipip.net/", timeout=5)
            resp.encoding = 'utf-8'
            html = resp.text
            match = re.search(r"当前 IP：([\d\.]+)\s+来自于：(.+?)\s{2,}", html)
            if match:
                self._local_ip = match.group(1)
                self._local_city = match.group(2)
            else:
                self._local_ip = None
                self._local_city = "北京"  # 默认城市，直接用城市名
        except Exception as e:
            self._local_ip = None
            self._local_city = "北京"
 
    async def get_weather_by_name(self, city_name):
        """使用城市名查询天气 - 根据测试结果优化"""
        if not self.weather_api_key:
            raise Exception("未配置天气API Key")
        
        print(f"🌤️ 查询城市天气: {city_name}")
        
        # 实况天气API
        live_url = f'https://restapi.amap.com/v3/weather/weatherInfo?city={city_name}&key={self.weather_api_key}&extensions=base'
        
        # 预报天气API
        forecast_url = f'https://restapi.amap.com/v3/weather/weatherInfo?city={city_name}&key={self.weather_api_key}&extensions=all'
        
        async with aiohttp.ClientSession() as session:
            # 获取实况天气
            print(f"   请求实况URL: {live_url}")
            async with session.get(live_url) as resp:
                live_data = await resp.json()
                print(f"   实况API响应状态: {live_data.get('status')}")
                
                if live_data.get('status') != '1':
                    raise Exception(f"实况天气查询失败: {live_data.get('info', '未知错误')}")
                
                if not live_data.get('lives'):
                    raise Exception("未获取到实况天气数据")
                
                current = live_data['lives'][0]
                print(f"   ✅ 实况天气获取成功: {current['weather']} {current['temperature']}°C")
            
            # 获取预报天气
            print(f"   请求预报URL: {forecast_url}")
            async with session.get(forecast_url) as resp:
                forecast_data = await resp.json()
                
                forecasts = []
                if forecast_data.get('status') == '1' and 'forecasts' in forecast_data:
                    forecast_info = forecast_data['forecasts'][0]
                    forecasts = forecast_info.get('casts', [])
                    print(f"   ✅ 预报数据获取成功，共{len(forecasts)}天")
                else:
                    print(f"   ⚠️ 预报数据获取失败，仅返回实况数据")
        
        return current, forecasts
 
    def _extract_city_name(self, city_input):
        """从输入中提取城市名"""
        if not city_input:
            return self._local_city or "北京"
        
        city_str = city_input.strip()
        
        # 处理"北京 北京"格式，取后面的城市名
        if ' ' in city_str:
            parts = city_str.split()
            city_name = parts[-1]  # 取最后一个作为城市名
        else:
            city_name = city_str
        
        # 处理"中国 北京 北京"这种格式
        if city_name.startswith('中国'):
            city_name = city_name[2:].strip()
            if ' ' in city_name:
                city_name = city_name.split()[-1]
        
        print(f"🏙️ 原始输入: {city_input} -> 提取城市名: {city_name}")
        return city_name
 
    async def handle(self, action=None, ip=None, city=None, query=None, format=None, **kwargs):
        """统一处理入口 - 使用城市名查询"""
        print(f"🎯 WeatherTimeTool.handle 被调用:")
        print(f"   action: {action}")
        print(f"   city: {city}")
        
        # 提取城市名
        city_name = self._extract_city_name(city)
        print(f"   最终使用城市名: {city_name}")
 
        # 时间查询
        if action in ['time', 'get_time', 'current_time']:
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            return {
                'status': 'ok',
                'message': '当前系统时间',
                'data': {
                    'time': current_time,
                    'city': city_name
                }
            }
 
        # 天气查询
        try:
            current, forecasts = await self.get_weather_by_name(city_name)
            
            if action in ['today_weather', 'current_weather', 'today']:
                return {
                    'status': 'ok',
                    'city': current.get('city', city_name),
                    'weather': {
                        'temperature': f"{current.get('temperature', '')}°C",
                        'weather': current.get('weather', ''),
                        'humidity': f"{current.get('humidity', '')}%",
                        'wind_direction': current.get('winddirection', ''),
                        'wind_power': current.get('windpower', ''),
                        'report_time': current.get('reporttime', ''),
                        'province': current.get('province', '')
                    }
                }
            elif action in ['forecast_weather', 'future_weather', 'forecast']:
                forecast_list = []
                for forecast in forecasts[:3]:  # 未来3天
                    forecast_list.append({
                        'date': forecast.get('date', ''),
                        'dayweather': forecast.get('dayweather', ''),
                        'nightweather': forecast.get('nightweather', ''),
                        'daytemp': f"{forecast.get('daytemp', '')}°C",
                        'nighttemp': f"{forecast.get('nighttemp', '')}°C",
                        'daywind': forecast.get('daywind', ''),
                        'nightwind': forecast.get('nightwind', '')
                    })
                
                return {
                    'status': 'ok',
                    'city': current.get('city', city_name),
                    'forecast': forecast_list
                }
            else:
                return {'status': 'error', 'message': f'未知操作: {action}'}
                
        except Exception as e:
            print(f"❌ 天气查询失败: {e}")
            import traceback
            traceback.print_exc()
            return {'status': 'error', 'message': f'天气查询失败: {str(e)}'}


class WeatherTimeAgent:
    """天气和时间Agent"""
    def __init__(self):
        self._tool = WeatherTimeTool()
        
        # 获取本地城市信息
        local_city = getattr(self._tool, '_local_city', '未知城市')
        api_key_status = "已配置" if self._tool.weather_api_key else "未配置"
        
        sys.stderr.write(f'✅ WeatherTimeAgent初始化完成，本地城市：{local_city}，API Key：{api_key_status}\n')
 
    async def handle_handoff(self, task: dict) -> str:
        try:
            action = task.get("tool_name")
            if not action:
                return json.dumps({"status": "error", "message": "缺少tool_name参数"}, ensure_ascii=False)
            
            result = await self._tool.handle(
                action=action,
                city=task.get("city"),
                ip=task.get("ip"),
                query=task.get("query"),
                format=task.get("format")
            )
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)
    """天气和时间Agent"""
    def __init__(self):
        self._tool = WeatherTimeTool()
        city_str = getattr(self._tool, '_local_city', '未知城市')
        api_key_status = "已配置" if self._tool.weather_api_key else "未配置"
        sys.stderr.write(f'✅ WeatherTimeAgent初始化完成，本地城市：{city_str}，API Key：{api_key_status}\n')
 
    async def handle_handoff(self, task: dict) -> str:
        try:
            action = task.get("tool_name")
            if not action:
                return json.dumps({"status": "error", "message": "缺少tool_name参数"}, ensure_ascii=False)
            
            result = await self._tool.handle(
                action=action,
                city=task.get("city"),
                ip=task.get("ip"),
                query=task.get("query"),
                format=task.get("format")
            )
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False)