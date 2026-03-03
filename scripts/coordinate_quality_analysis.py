import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import re

def load_data(file_path: str) -> pd.DataFrame:
    """Load the shelter data from CSV file."""
    df = pd.read_csv(file_path, encoding='utf-8')
    return df

def detect_coordinate_system(df: pd.DataFrame) -> Dict[str, any]:
    """Detect if coordinates are in EPSG:3826 (TWD97) or EPSG:4326 (WGS84)."""
    results = {
        'coordinate_system': 'unknown',
        'reasoning': '',
        'evidence': []
    }
    
    # Check coordinate ranges
    longitudes = df['經度'].dropna()
    latitudes = df['緯度'].dropna()
    
    # Remove (0,0) points for analysis
    valid_coords = df[(df['經度'] != 0) & (df['緯度'] != 0)]
    valid_longitudes = valid_coords['經度']
    valid_latitudes = valid_coords['緯度']
    
    # Taiwan coordinate ranges
    # WGS84 (EPSG:4326): Long: 119-123, Lat: 21-26
    # TWD97 (EPSG:3826): X: 170000-350000, Y: 2400000-2800000
    
    lon_min, lon_max = valid_longitudes.min(), valid_longitudes.max()
    lat_min, lat_max = valid_latitudes.min(), valid_latitudes.max()
    
    results['evidence'].append(f"Longitude range: {lon_min:.3f} to {lon_max:.3f}")
    results['evidence'].append(f"Latitude range: {lat_min:.3f} to {lat_max:.3f}")
    
    # Check if coordinates fall within Taiwan WGS84 bounds
    taiwan_wgs84_mask = (
        (valid_longitudes >= 119) & (valid_longitudes <= 123) &
        (valid_latitudes >= 21) & (valid_latitudes <= 26)
    )
    
    # Check if coordinates look like TWD97
    twd97_mask = (
        (valid_longitudes >= 170000) & (valid_longitudes <= 350000) &
        (valid_latitudes >= 2400000) & (valid_latitudes <= 2800000)
    )
    
    wgs84_count = taiwan_wgs84_mask.sum()
    twd97_count = twd97_mask.sum()
    total_valid = len(valid_coords)
    
    results['evidence'].append(f"Points in WGS84 range: {wgs84_count}/{total_valid} ({wgs84_count/total_valid*100:.1f}%)")
    results['evidence'].append(f"Points in TWD97 range: {twd97_count}/{total_valid} ({twd97_count/total_valid*100:.1f}%)")
    
    if wgs84_count > total_valid * 0.9:
        results['coordinate_system'] = 'EPSG:4326 (WGS84)'
        results['reasoning'] = 'Most coordinates fall within Taiwan longitude (119-123°) and latitude (21-26°) ranges'
    elif twd97_count > total_valid * 0.9:
        results['coordinate_system'] = 'EPSG:3826 (TWD97)'
        results['reasoning'] = 'Most coordinates fall within TWD97 X (170000-350000m) and Y (2400000-2800000m) ranges'
    else:
        results['coordinate_system'] = 'mixed_or_error'
        results['reasoning'] = 'Coordinates appear to be mixed or contain errors'
    
    return results

def detect_outliers(df: pd.DataFrame) -> Dict[str, any]:
    """Detect coordinate outliers including points outside Taiwan and (0,0) points."""
    outliers = {
        'total_points': len(df),
        'zero_coordinates': [],
        'outside_taiwan': [],
        'summary': {}
    }
    
    # Find (0,0) points
    zero_mask = (df['經度'] == 0) & (df['緯度'] == 0)
    zero_points = df[zero_mask]
    outliers['zero_coordinates'] = zero_points[['序號', '避難收容處所名稱', '經度', '緯度']].to_dict('records')
    
    # Find points outside Taiwan (assuming WGS84)
    taiwan_mask = (
        (df['經度'] >= 119) & (df['經度'] <= 123) &
        (df['緯度'] >= 21) & (df['緯度'] <= 26)
    )
    outside_points = df[~taiwan_mask & ~zero_mask]
    outliers['outside_taiwan'] = outside_points[['序號', '避難收容處所名稱', '經度', '緯度']].to_dict('records')
    
    outliers['summary'] = {
        'zero_coordinates_count': len(zero_points),
        'outside_taiwan_count': len(outside_points),
        'valid_coordinates_count': len(df) - len(zero_points) - len(outside_points),
        'zero_coordinates_percentage': len(zero_points) / len(df) * 100,
        'outside_taiwan_percentage': len(outside_points) / len(df) * 100
    }
    
    return outliers

def classify_indoor_outdoor(facility_name: str) -> bool:
    """Classify facility as indoor (True) or outdoor (False) based on name."""
    if pd.isna(facility_name):
        return False
    
    facility_name = str(facility_name).strip()
    
    # Outdoor keywords
    outdoor_keywords = [
        '公園', '廣場', '操場', '運動場', '球場', '草地', '開放空間',
        '停車場', '河濱', '海濱', '廣域', '露天'
    ]
    
    # Indoor keywords  
    indoor_keywords = [
        '學校', '國小', '國中', '高中', '大學', '活動中心', '社區活動中心',
        '禮堂', '體育館', '圖書館', '辦公處', '公所', '鄉公所', '鎮公所',
        '市公所', '區公所', '村里', '村辦公處', '里辦公處', '教室', '會議室',
        '收容所', '避難所', '中心', '大廳', '館', '棟', '樓'
    ]
    
    # Check for outdoor keywords first (more specific)
    for keyword in outdoor_keywords:
        if keyword in facility_name:
            return False
    
    # Check for indoor keywords
    for keyword in indoor_keywords:
        if keyword in facility_name:
            return True
    
    # Default assumption: most shelters are indoor
    return True

def enhance_data(df: pd.DataFrame) -> pd.DataFrame:
    """Add is_indoor column based on facility name classification."""
    df = df.copy()
    df['is_indoor'] = df['避難收容處所名稱'].apply(classify_indoor_outdoor)
    return df

def generate_audit_report(df: pd.DataFrame, coord_analysis: Dict, outliers: Dict, enhanced_df: pd.DataFrame) -> str:
    """Generate comprehensive audit report."""
    report = f"""# 避難收容處所座標品質審核報告

## 概要
- **總點位數量**: {outliers['total_points']}
- **分析日期**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}

## 座標系統分析

### 檢測結果
- **座標系統**: {coord_analysis['coordinate_system']}
- **判斷依據**: {coord_analysis['reasoning']}

### 證據
"""
    for evidence in coord_analysis['evidence']:
        report += f"- {evidence}\n"
    
    report += f"""
## 離群值分析

### 統計摘要
- **零座標點位 (0,0)**: {outliers['summary']['zero_coordinates_count']} 個 ({outliers['summary']['zero_coordinates_percentage']:.1f}%)
- **台灣邊界外點位**: {outliers['summary']['outside_taiwan_count']} 個 ({outliers['summary']['outside_taiwan_percentage']:.1f}%)
- **有效座標點位**: {outliers['summary']['valid_coordinates_count']} 個

### 零座標點位詳情
"""
    
    if outliers['zero_coordinates']:
        for point in outliers['zero_coordinates'][:10]:  # Show first 10
            report += f"- 序號 {point['序號']}: {point['避難收容處所名稱']} ({point['經度']}, {point['緯度']})\n"
        if len(outliers['zero_coordinates']) > 10:
            report += f"- ... 還有 {len(outliers['zero_coordinates']) - 10} 個零座標點位\n"
    else:
        report += "- 無零座標點位\n"
    
    report += "\n### 台灣邊界外點位詳情\n"
    
    if outliers['outside_taiwan']:
        for point in outliers['outside_taiwan'][:10]:  # Show first 10
            report += f"- 序號 {point['序號']}: {point['避難收容處所名稱']} ({point['經度']}, {point['緯度']})\n"
        if len(outliers['outside_taiwan']) > 10:
            report += f"- ... 還有 {len(outliers['outside_taiwan']) - 10} 個邊界外點位\n"
    else:
        report += "- 無邊界外點位\n"
    
    # Indoor/Outdoor classification summary
    indoor_count = enhanced_df['is_indoor'].sum()
    outdoor_count = len(enhanced_df) - indoor_count
    
    report += f"""
## 資料增強結果

### 室內/室外分類
- **室內設施**: {indoor_count} 個 ({indoor_count/len(enhanced_df)*100:.1f}%)
- **室外設施**: {outdoor_count} 個 ({outdoor_count/len(enhanced_df)*100:.1f}%)

### 分類規則
- **室內設施**: 學校、活動中心、禮堂、體育館、辦公處所等
- **室外設施**: 公園、廣場、操場、運動場等開放空間

## 建議

### 座標品質改善
1. **零座標點位**: 建議確認實際位置並更新座標
2. **邊界外點位**: 需要人工檢核是否為座標錯誤或特殊離島位置
3. **座標系統**: 確認所有點位使用相同座標系統以避免混淆

### 資料完整性
- 所有點位已新增 `is_indoor` 欄位進行室內/室外分類
- 建議定期更新座標資訊以確保準確性
"""
    
    return report

def main():
    # Load data
    file_path = r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\data\避難收容處所點位檔案v9.csv"
    df = load_data(file_path)
    
    # Analyze coordinate system
    coord_analysis = detect_coordinate_system(df)
    
    # Detect outliers
    outliers = detect_outliers(df)
    
    # Enhance data with indoor/outdoor classification
    enhanced_df = enhance_data(df)
    
    # Save enhanced data
    enhanced_df.to_csv(r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\data\避難收容處所點位檔案v9_enhanced.csv", index=False, encoding='utf-8-sig')
    
    # Generate audit report
    report = generate_audit_report(df, coord_analysis, outliers, enhanced_df)
    
    # Save audit report
    with open(r"g:\我的雲端硬碟\GoodNotes\遙測與空間資訊之分析與應用\aqi-analysis\audit_report.md", "w", encoding="utf-8") as f:
        f.write(report)
    
    print("分析完成！")
    print(f"- 座標系統: {coord_analysis['coordinate_system']}")
    print(f"- 零座標點位: {outliers['summary']['zero_coordinates_count']} 個")
    print(f"- 邊界外點位: {outliers['summary']['outside_taiwan_count']} 個")
    print(f"- 增強資料已儲存至: data\\避難收容處所點位檔案v9_enhanced.csv")
    print(f"- 審核報告已儲存至: audit_report.md")

if __name__ == "__main__":
    main()
