#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
即時 AQI 監測程式
串接環境部 API 獲取全台即時 AQI 數據，並使用 Folium 在地圖上標示測站位置
"""

import os
import requests
import folium
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime
import sys
import math

# 設定控制台編碼
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())

# 載入環境變數
load_dotenv()

# 台北車站座標
TAIPEI_STATION = {
    'name': '台北車站',
    'lat': 25.0478,
    'lon': 121.5170
}

def calculate_distance(lat1, lon1, lat2, lon2):
    """
    使用 Haversine 公式計算兩點間的距離（公里）
    """
    R = 6371  # 地球半徑（公里）
    
    # 將經緯度轉換為弧度
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # 計算差值
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Haversine 公式
    a = (math.sin(dlat/2)**2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2)
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

# AQI 顏色對應 - 基於數值範圍
def get_aqi_color(aqi_value):
    """根據 AQI 數值返回對應顏色"""
    try:
        aqi = int(aqi_value)
        if aqi <= 50:
            return '#00E400'  # 綠色
        elif aqi <= 100:
            return '#FFFF00'  # 黃色
        else:
            return '#FF0000'  # 紅色
    except (ValueError, TypeError):
        return '#808080'  # 灰色 (無效數值)

def get_aqi_data():
    """從環境部 API 獲取即時 AQI 數據"""
    api_key = os.getenv('MOENV_API_KEY')
    
    if not api_key:
        print("錯誤：請在 .env 檔案中設定 MOENV_API_KEY")
        return None
    
    # 環境部開放平台 API - 即時空氣品質指標
    # 嘗試多個可能的端點
    urls = [
        "https://data.epa.gov.tw/api/v2/aqx_p_432",
        "https://opendata.epa.gov.tw/api/v1/AQI",
        "https://data.moenv.gov.tw/api/v2/aqx_p_432"
    ]
    
    for url in urls:
        try:
            print(f"嘗試連接：{url}")
            params = {
                'api_key': api_key,
                'format': 'json'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if isinstance(data, dict):
                if data.get('success') or 'records' in data:
                    records = data.get('records', data)
                    print(f"[成功] 從 {url} 獲取資料")
                    return records
            elif isinstance(data, list) and len(data) > 0:
                # 處理直接返回列表的格式
                print(f"[成功] 從 {url} 獲取資料")
                return data
                
        except requests.exceptions.RequestException as e:
            print(f"[失敗] {url} 連線失敗：{e}")
            continue
        except Exception as e:
            print(f"[失敗] {url} 資料解析錯誤：{e}")
            continue
    
    print("[錯誤] 所有 API 端點都無法連接")
    return None

def create_aqi_map(aqi_data):
    """建立 AQI 地圖"""
    if not aqi_data:
        print("沒有資料可建立地圖")
        return None
    
    # 計算台灣中心點作為地圖初始位置
    taiwan_center = [23.8, 120.9]
    
    # 建立地圖
    m = folium.Map(
        location=taiwan_center,
        zoom_start=7,
        tiles='OpenStreetMap'
    )
    
    # 添加測站標記
    for station in aqi_data:
        try:
            # 解析座標
            lat = float(station.get('latitude', 0))
            lon = float(station.get('longitude', 0))
            
            if lat == 0 or lon == 0:
                continue
                
            # 獲取 AQI 相關資訊
            site_name = station.get('sitename', '未知測站')
            county = station.get('county', '未知縣市')
            aqi = station.get('aqi', 'N/A')
            
            # 根據 AQI 數值決定顏色
            color = get_aqi_color(aqi)
            
            # 建立簡化的彈出視窗內容
            popup_html = f"""
            <b>{site_name}</b><br>
            所在地: {county}<br>
            AQI: {aqi}
            """
            
            # 添加圓形標記
            folium.CircleMarker(
                location=[lat, lon],
                radius=8,
                popup=folium.Popup(popup_html, max_width=300),
                color='black',
                weight=1,
                fillColor=color,
                fillOpacity=0.8
            ).add_to(m)
            
        except (ValueError, KeyError) as e:
            print(f"處理測站 {station.get('sitename', '未知')} 時發生錯誤：{e}")
            continue
    
    # 添加簡化的圖例
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 180px; height: 120px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:14px; padding: 10px">
    <h4>AQI 數值圖例</h4>
    <i class="fa fa-circle" style="color:#00E400"></i> 0-50 良好<br>
    <i class="fa fa-circle" style="color:#FFFF00"></i> 51-100 普通<br>
    <i class="fa fa-circle" style="color:#FF0000"></i> 101+ 不健康<br>
    </div>
    '''
    
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m

def calculate_distances(aqi_data):
    """計算每個測站到台北車站的距離"""
    if not aqi_data:
        return None
    
    results = []
    taipei_lat = TAIPEI_STATION['lat']
    taipei_lon = TAIPEI_STATION['lon']
    
    for station in aqi_data:
        try:
            # 獲取測站資訊
            site_name = station.get('sitename', '未知測站')
            county = station.get('county', '未知縣市')
            aqi = station.get('aqi', 'N/A')
            lat = float(station.get('latitude', 0))
            lon = float(station.get('longitude', 0))
            
            if lat == 0 or lon == 0:
                continue
            
            # 計算距離
            distance = calculate_distance(lat, lon, taipei_lat, taipei_lon)
            
            results.append({
                '測站名稱': site_name,
                '縣市': county,
                'AQI': aqi,
                '緯度': lat,
                '經度': lon,
                '距離台北車站(公里)': round(distance, 2)
            })
            
        except (ValueError, KeyError) as e:
            print(f"處理測站 {station.get('sitename', '未知')} 距離計算時發生錯誤：{e}")
            continue
    
    return results

def save_distance_results(distance_data):
    """將距離計算結果儲存到 CSV 檔案"""
    if not distance_data:
        print("沒有距離資料可儲存")
        return
    
    try:
        df = pd.DataFrame(distance_data)
        # 按距離排序
        df = df.sort_values('距離台北車站(公里)')
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'outputs/aqi_distance_analysis_{timestamp}.csv'
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"距離分析結果已儲存至：{filename}")
        
        # 顯示前5個最近的測站
        print("\n距離台北車站最近的5個測站：")
        print(df.head().to_string(index=False))
        
    except Exception as e:
        print(f"儲存距離分析結果時發生錯誤：{e}")

def save_data_to_csv(aqi_data):
    """將資料儲存到 CSV 檔案"""
    if not aqi_data:
        return
    
    try:
        df = pd.DataFrame(aqi_data)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'outputs/aqi_data_{timestamp}.csv'
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"資料已儲存至：{filename}")
    except Exception as e:
        print(f"儲存 CSV 檔案時發生錯誤：{e}")

def main():
    """主程式"""
    print("開始獲取即時 AQI 數據...")
    
    # 獲取 AQI 資料
    aqi_data = get_aqi_data()
    
    if not aqi_data:
        print("無法獲取 AQI 資料，程式結束")
        return
    
    print(f"成功獲取 {len(aqi_data)} 個測站的資料")
    
    # 儲存原始資料
    save_data_to_csv(aqi_data)
    
    # 計算距離分析
    print("\n正在計算測站到台北車站的距離...")
    distance_data = calculate_distances(aqi_data)
    
    if distance_data:
        save_distance_results(distance_data)
    
    # 建立地圖
    print("正在建立 AQI 地圖...")
    aqi_map = create_aqi_map(aqi_data)
    
    if aqi_map:
        # 儲存地圖
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        map_filename = f'outputs/aqi_map_{timestamp}.html'
        aqi_map.save(map_filename)
        print(f"AQI 地圖已儲存至：{map_filename}")
        print("請在瀏覽器中開啟 HTML 檔案查看地圖")
    else:
        print("建立地圖失敗")

if __name__ == "__main__":
    main()
