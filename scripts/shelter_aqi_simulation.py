import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2
from typing import List, Tuple, Dict

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance between two points on earth using Haversine formula."""
    R = 6371  # Earth's radius in kilometers
    
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    
    distance = R * c
    return distance

def load_data():
    """Load AQI and shelter data."""
    # Load AQI data
    aqi_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\aqi_data_20260225_144237.csv"
    aqi_df = pd.read_csv(aqi_file, encoding='utf-8')
    aqi_df = aqi_df.dropna(subset=['longitude', 'latitude'])
    
    # Load shelter data
    shelter_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\data\避難收容處所點位檔案v9_enhanced.csv"
    shelter_df = pd.read_csv(shelter_file, encoding='utf-8')
    shelter_df = shelter_df.dropna(subset=['經度', '緯度'])
    shelter_df = shelter_df[(shelter_df['經度'] != 0) & (shelter_df['緯度'] != 0)]
    
    return aqi_df, shelter_df

def find_nearest_aqi_station(shelter_lat: float, shelter_lon: float, aqi_df: pd.DataFrame) -> Tuple[pd.Series, float]:
    """Find the nearest AQI station to a shelter."""
    min_distance = float('inf')
    nearest_station = None
    
    for idx, station in aqi_df.iterrows():
        distance = haversine_distance(
            shelter_lat, shelter_lon,
            station['latitude'], station['longitude']
        )
        
        if distance < min_distance:
            min_distance = distance
            nearest_station = station
    
    return nearest_station, min_distance

def inject_scenario(aqi_df: pd.DataFrame, target_station: str = None) -> pd.DataFrame:
    """Inject scenario by setting specific station AQI to 150."""
    aqi_df_sim = aqi_df.copy()
    
    if target_station is None:
        # Default to Kaohsiung stations if not specified
        kaohsiung_stations = aqi_df_sim[aqi_df_sim['county'].str.contains('高雄', na=False)]
        if len(kaohsiung_stations) > 0:
            target_station = kaohsiung_stations.iloc[0]['sitename']
        else:
            # Fallback to any station
            target_station = aqi_df_sim.iloc[0]['sitename']
    
    # Inject high AQI scenario
    mask = aqi_df_sim['sitename'] == target_station
    original_aqi = aqi_df_sim.loc[mask, 'aqi'].iloc[0] if mask.any() else 0
    
    aqi_df_sim.loc[mask, 'aqi'] = 150
    aqi_df_sim.loc[mask, 'status'] = '對敏感族群不健康'
    
    print(f"情境注入: {target_station} AQI 從 {original_aqi} 調整為 150")
    
    return aqi_df_sim, target_station

def analyze_shelter_risk(shelter_df: pd.DataFrame, aqi_df: pd.DataFrame) -> pd.DataFrame:
    """Analyze risk for each shelter based on nearest AQI station."""
    results = []
    
    print("正在分析避難所風險...")
    
    for idx, shelter in shelter_df.iterrows():
        # Find nearest AQI station
        nearest_station, distance = find_nearest_aqi_station(
            shelter['緯度'], shelter['經度'], aqi_df
        )
        
        # Determine risk level
        aqi_value = nearest_station['aqi']
        is_outdoor = not shelter['is_indoor']
        
        if pd.isna(aqi_value) or aqi_value == '':
            risk_level = '無資料'
            risk_reason = 'AQI資料缺失'
        else:
            aqi_value = float(aqi_value)
            if aqi_value > 100:
                risk_level = '高風險'
                risk_reason = f'最近AQI測站值 {aqi_value} > 100'
            elif aqi_value > 50 and is_outdoor:
                risk_level = '警告'
                risk_reason = f'最近AQI測站值 {aqi_value} > 50 且為室外設施'
            else:
                risk_level = '低風險'
                risk_reason = 'AQI值正常或為室內設施'
        
        result = {
            '避難所序號': shelter['序號'],
            '避難所名稱': shelter['避難收容處所名稱'],
            '避難所類型': '室內' if shelter['is_indoor'] else '室外',
            '避難所座標_緯度': shelter['緯度'],
            '避難所座標_經度': shelter['經度'],
            '最近AQI測站': nearest_station['sitename'],
            '測站縣市': nearest_station['county'],
            '測站AQI值': aqi_value,
            '測站狀態': nearest_station['status'],
            '距離測站_km': round(distance, 2),
            '風險等級': risk_level,
            '風險原因': risk_reason
        }
        
        results.append(result)
        
        # Progress indicator
        if (idx + 1) % 1000 == 0:
            print(f"已處理 {idx + 1}/{len(shelter_df)} 個避難所")
    
    return pd.DataFrame(results)

def generate_analysis_report(analysis_df: pd.DataFrame, target_station: str) -> str:
    """Generate analysis report."""
    total_shelters = len(analysis_df)
    high_risk_count = len(analysis_df[analysis_df['風險等級'] == '高風險'])
    warning_count = len(analysis_df[analysis_df['風險等級'] == '警告'])
    low_risk_count = len(analysis_df[analysis_df['風險等級'] == '低風險'])
    no_data_count = len(analysis_df[analysis_df['風險等級'] == '無資料'])
    
    report = f"""# 避難所AQI風險分析報告

## 情境模擬設定
- **目標測站**: {target_station}
- **注入AQI值**: 150 (對敏感族群不健康)
- **分析日期**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}

## 風險分析結果

### 統計摘要
- **總避難所數量**: {total_shelters}
- **高風險**: {high_risk_count} 個 ({high_risk_count/total_shelters*100:.1f}%)
- **警告**: {warning_count} 個 ({warning_count/total_shelters*100:.1f}%)
- **低風險**: {low_risk_count} 個 ({low_risk_count/total_shelters*100:.1f}%)
- **無資料**: {no_data_count} 個 ({no_data_count/total_shelters*100:.1f}%)

### 高風險避難所詳情
"""
    
    high_risk_shelters = analysis_df[analysis_df['風險等級'] == '高風險']
    if len(high_risk_shelters) > 0:
        for _, shelter in high_risk_shelters.head(20).iterrows():
            report += f"- **{shelter['避難所名稱']}** (序號: {shelter['避難所序號']})\n"
            report += f"  - 類型: {shelter['避難所類型']}\n"
            report += f"  - 最近測站: {shelter['最近AQI測站']} (AQI: {shelter['測站AQI值']})\n"
            report += f"  - 距離: {shelter['距離測站_km']} km\n\n"
        
        if len(high_risk_shelters) > 20:
            report += f"... 還有 {len(high_risk_shelters) - 20} 個高風險避難所\n\n"
    else:
        report += "- 無高風險避難所\n\n"
    
    report += f"""### 警告等級避難所
"""
    
    warning_shelters = analysis_df[analysis_df['風險等級'] == '警告']
    if len(warning_shelters) > 0:
        for _, shelter in warning_shelters.head(10).iterrows():
            report += f"- **{shelter['避難所名稱']}** (序號: {shelter['避難所序號']})\n"
            report += f"  - 最近測站: {shelter['最近AQI測站']} (AQI: {shelter['測站AQI值']})\n"
            report += f"  - 距離: {shelter['距離測站_km']} km\n\n"
        
        if len(warning_shelters) > 10:
            report += f"... 還有 {len(warning_shelters) - 10} 個警告等級避難所\n\n"
    else:
        report += "- 無警告等級避難所\n\n"
    
    report += f"""## 分析結論

情境模擬成功觸發風險預警機制：
- 共識別出 {high_risk_count} 個高風險避難所
- {warning_count} 個警告等級避難所需要特別關注
- 驗證了空氣品質與避難所風險評估的關聯性

## 建議

1. **高風險避難所**: 建議準備空氣清淨設備或考慮替代避難地點
2. **警告等級避難所**: 室外設施應加強空氣品質監測
3. **應變預案**: 針對高風險區域制定專門的空氣污染應變計畫
"""
    
    return report

def main():
    print("=== 避難所AQI風險情境模擬分析 ===\n")
    
    # Load data
    print("載入資料...")
    aqi_df, shelter_df = load_data()
    print(f"AQI測站數量: {len(aqi_df)}")
    print(f"避難所數量: {len(shelter_df)}")
    
    # Check if all AQI values are below 50 (good air quality)
    max_aqi = aqi_df['aqi'].max()
    print(f"當前最高AQI值: {max_aqi}")
    
    if max_aqi < 50:
        print("\n[情況] 當天全台空氣品質良好 (AQI均低於50)，開始情境模擬...")
        should_simulate = True
    else:
        print(f"\n[情況] 當天已有空氣品質不佳區域 (最高AQI: {max_aqi})，仍進行情境模擬驗證...")
        should_simulate = True
    
    if should_simulate:
        # Inject scenario
        aqi_df_sim, target_station = inject_scenario(aqi_df)
        
        # Analyze shelter risk
        print("\n分析避難所風險...")
        analysis_df = analyze_shelter_risk(shelter_df, aqi_df_sim)
        
        # Save results
        output_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\shelter_aqi_analysis.csv"
        analysis_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"分析結果已儲存至: {output_file}")
        
        # Generate report
        report = generate_analysis_report(analysis_df, target_station)
        report_file = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\outputs\shelter_aqi_simulation_report.md"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"分析報告已儲存至: {report_file}")
        
        # Print summary
        high_risk_count = len(analysis_df[analysis_df['風險等級'] == '高風險'])
        warning_count = len(analysis_df[analysis_df['風險等級'] == '警告'])
        
        print(f"\n=== 模擬結果摘要 ===")
        print(f"目標測站: {target_station}")
        print(f"高風險避難所: {high_risk_count} 個")
        print(f"警告等級避難所: {warning_count} 個")
        
        if high_risk_count > 0:
            print("[成功] 情境模擬成功 - 已觸發高風險預警")
        else:
            print("[注意] 未觸發高風險預警，可能需要調整情境參數")

if __name__ == "__main__":
    main()
