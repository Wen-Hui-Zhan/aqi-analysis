import pandas as pd
import folium
from folium import plugins
import numpy as np
from typing import Dict, List, Tuple
import json

def load_aqi_data(file_path: str) -> pd.DataFrame:
    """Load AQI station data."""
    df = pd.read_csv(file_path, encoding='utf-8')
    # Remove rows with missing coordinates
    df = df.dropna(subset=['longitude', 'latitude'])
    return df

def load_shelter_data(file_path: str) -> pd.DataFrame:
    """Load evacuation shelter data."""
    df = pd.read_csv(file_path, encoding='utf-8')
    # Remove rows with missing coordinates
    df = df.dropna(subset=['經度', '緯度'])
    # Remove (0,0) coordinates
    df = df[(df['經度'] != 0) & (df['緯度'] != 0)]
    return df

def get_aqi_color(aqi_value: float) -> str:
    """Get color based on AQI value."""
    if pd.isna(aqi_value) or aqi_value == '':
        return '#808080'  # Gray for missing data
    
    aqi_value = float(aqi_value)
    if aqi_value <= 50:
        return '#00E400'  # Green - Good
    elif aqi_value <= 100:
        return '#FFFF00'  # Yellow - Moderate
    elif aqi_value <= 150:
        return '#FF7E00'  # Orange - Unhealthy for Sensitive Groups
    elif aqi_value <= 200:
        return '#FF0000'  # Red - Unhealthy
    elif aqi_value <= 300:
        return '#8F3F97'  # Purple - Very Unhealthy
    else:
        return '#7E0023'  # Maroon - Hazardous

def get_aqi_level(aqi_value: float) -> str:
    """Get AQI level description."""
    if pd.isna(aqi_value) or aqi_value == '':
        return '無資料'
    
    aqi_value = float(aqi_value)
    if aqi_value <= 50:
        return '良好'
    elif aqi_value <= 100:
        return '普通'
    elif aqi_value <= 150:
        return '對敏感族群不健康'
    elif aqi_value <= 200:
        return '對所有族群不健康'
    elif aqi_value <= 300:
        return '非常不健康'
    else:
        return '危險'

def create_folium_map(aqi_df: pd.DataFrame, shelter_df: pd.DataFrame) -> folium.Map:
    """Create interactive Folium map with AQI stations and shelters."""
    
    # Calculate center of Taiwan
    taiwan_center = [23.8, 120.9]
    
    # Create base map
    m = folium.Map(
        location=taiwan_center,
        zoom_start=8,
        tiles='OpenStreetMap'
    )
    
    # Add layer control
    feature_groups = {
        'AQI 測站': folium.FeatureGroup(name='AQI 測站'),
        '室內避難所': folium.FeatureGroup(name='室內避難所'),
        '室外避難所': folium.FeatureGroup(name='室外避難所')
    }
    
    # Add AQI stations
    for idx, row in aqi_df.iterrows():
        aqi_value = row['aqi']
        color = get_aqi_color(aqi_value)
        level = get_aqi_level(aqi_value)
        
        popup_content = f"""
        <b>{row['sitename']} 測站</b><br>
        縣市: {row['county']}<br>
        AQI: {aqi_value}<br>
        等級: {level}<br>
        主要污染物: {row['pollutant'] if pd.notna(row['pollutant']) else '無'}<br>
        PM2.5: {row['pm2.5'] if pd.notna(row['pm2.5']) else '無'}<br>
        更新時間: {row['publishtime']}
        """
        
        folium.CircleMarker(
            location=[row['latitude'], row['longitude']],
            radius=8,
            popup=folium.Popup(popup_content, max_width=300),
            tooltip=f"{row['sitename']} - AQI: {aqi_value} ({level})",
            fillColor=color,
            color='black',
            weight=1,
            fillOpacity=0.8
        ).add_to(feature_groups['AQI 測站'])
    
    # Add evacuation shelters
    ocean_shelters = []  # Track shelters in ocean for validation
    
    for idx, row in shelter_df.iterrows():
        lat = row['緯度']
        lon = row['經度']
        is_indoor = row['is_indoor']
        name = row['避難收容處所名稱']
        
        # Check if shelter is in ocean (basic validation)
        # Taiwan roughly bounded by: 119-123°E, 21-26°N
        if not (119 <= lon <= 123 and 21 <= lat <= 26):
            ocean_shelters.append({
                'name': name,
                'lat': lat,
                'lon': lon,
                '序號': row['序號']
            })
        
        # Determine icon and color
        if is_indoor:
            icon_color = 'blue'
            icon_symbol = 'home'
            layer_name = '室內避難所'
        else:
            icon_color = 'green'
            icon_symbol = 'tree'
            layer_name = '室外避難所'
        
        popup_content = f"""
        <b>{name}</b><br>
        類型: {'室內' if is_indoor else '室外'}<br>
        地址: {row['避難收容處所地址'] if pd.notna(row['避難收容處所地址']) else '無'}<br>
        縣市: {row['縣市及鄉鎮市區'] if pd.notna(row['縣市及鄉鎮市區']) else '無'}<br>
        預計收容人數: {row['預計收容人數'] if pd.notna(row['預計收容人數']) else '無'}<br>
        適用災害類別: {row['適用災害類別'] if pd.notna(row['適用災害類別']) else '無'}<br>
        座標: ({lat:.6f}, {lon:.6f})
        """
        
        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_content, max_width=300),
            tooltip=f"{name} ({'室內' if is_indoor else '室外'})",
            icon=folium.Icon(
                color=icon_color,
                icon=icon_symbol,
                prefix='fa'
            )
        ).add_to(feature_groups[layer_name])
    
    # Add all feature groups to map
    for fg in feature_groups.values():
        fg.add_to(m)
    
    # Add layer control
    folium.LayerControl().add_to(m)
    
    # Add legend for AQI
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 200px; height: 200px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:14px; padding: 10px">
    <h4>AQI 等級圖例</h4>
    <i class="fa fa-circle" style="color:#00E400"></i> 良好 (0-50)<br>
    <i class="fa fa-circle" style="color:#FFFF00"></i> 普通 (51-100)<br>
    <i class="fa fa-circle" style="color:#FF7E00"></i> 對敏感族群不健康 (101-150)<br>
    <i class="fa fa-circle" style="color:#FF0000"></i> 對所有族群不健康 (151-200)<br>
    <i class="fa fa-circle" style="color:#8F3F97"></i> 非常不健康 (201-300)<br>
    <i class="fa fa-circle" style="color:#7E0023"></i> 危險 (300+)<br>
    <i class="fa fa-circle" style="color:#808080"></i> 無資料<br>
    <br>
    <h4>避難所圖例</h4>
    <i class="fa fa-home" style="color:blue"></i> 室內避難所<br>
    <i class="fa fa-tree" style="color:green"></i> 室外避難所
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m, ocean_shelters

def generate_validation_report(ocean_shelters: List[Dict], total_shelters: int) -> str:
    """Generate validation report for shelters in ocean."""
    report = f"""# 避難所座標驗證報告

## 驗證結果
- **總避難所數量**: {total_shelters}
- **海洋中避難所數量**: {len(ocean_shelters)}
- **異常比例**: {len(ocean_shelters)/total_shelters*100:.2f}%

## 位於海洋中的避難所
"""
    
    if ocean_shelters:
        for shelter in ocean_shelters[:20]:  # Show first 20
            report += f"- 序號 {shelter['序號']}: {shelter['name']} ({shelter['lat']:.6f}, {shelter['lon']:.6f})\n"
        
        if len(ocean_shelters) > 20:
            report += f"- ... 還有 {len(ocean_shelters) - 20} 個異常點位\n"
    else:
        report += "- 無發現位於海洋中的避難所\n"
    
    report += f"""
## 驗證結論
"""
    
    if len(ocean_shelters) > 0:
        report += f"⚠️ **驗證失敗**: 發現 {len(ocean_shelters)} 個避難所位於台灣邊界外，可能為座標錯誤或離島地區。\n"
        report += "建議人工檢核這些點位的座標準確性。\n"
    else:
        report += "✅ **驗證通過**: 所有避難所座標均在合理範圍內。\n"
    
    return report

def main():
    # Load data with absolute paths
    aqi_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\aqi_data_20260225_144237.csv"
    shelter_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\data\避難收容處所點位檔案v9_enhanced.csv"
    
    print("載入資料...")
    aqi_df = load_aqi_data(aqi_file)
    shelter_df = load_shelter_data(shelter_file)
    
    print(f"AQI 測站數量: {len(aqi_df)}")
    print(f"避難所數量: {len(shelter_df)}")
    
    # Create map
    print("建立地圖...")
    m, ocean_shelters = create_folium_map(aqi_df, shelter_df)
    
    # Save map
    map_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\aqi_shelter_map.html"
    m.save(map_file)
    print(f"地圖已儲存至: {map_file}")
    
    # Generate validation report
    validation_report = generate_validation_report(ocean_shelters, len(shelter_df))
    
    # Save validation report
    report_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\shelter_validation_report.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(validation_report)
    print(f"驗證報告已儲存至: {report_file}")
    
    # Print summary
    print("\n=== 分析摘要 ===")
    print(f"AQI 測站: {len(aqi_df)} 個")
    print(f"避難所總數: {len(shelter_df)} 個")
    print(f"室內避難所: {shelter_df['is_indoor'].sum()} 個")
    print(f"室外避難所: {len(shelter_df) - shelter_df['is_indoor'].sum()} 個")
    print(f"異常座標點位: {len(ocean_shelters)} 個")
    
    if ocean_shelters:
        print("\n[警告] 發現異常座標點位，請查看驗證報告")
    else:
        print("\n[成功] 所有座標驗證通過")

if __name__ == "__main__":
    main()
