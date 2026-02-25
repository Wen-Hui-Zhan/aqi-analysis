# AQI 即時監測分析系統

## 專案描述
串接環境部 API 獲取全台即時 AQI 數據，並使用 Folium 在地圖上標示測站位置，同時計算各測站到台北車站的距離。

## 功能特色
- 🌐 **即時數據獲取**：從環境部開放平台 API 獲取全台 85 個測站的即時 AQI 數據
- 🗺️ **互動式地圖**：使用 Folium 建立地圖，根據 AQI 數值分色顯示測站
- 📏 **距離分析**：計算每個測站到台北車站的距離（公里）
- 📊 **資料匯出**：自動生成 CSV 報告和 HTML 地圖檔案

## AQI 分色標準
- 🟢 **0-50**：綠色（良好）
- 🟡 **51-100**：黃色（普通）
- 🔴 **101+**：紅色（不健康）

## 檔案結構
```
HW01/
├── aqi_monitor.py          # 主程式
├── requirements.txt        # Python 套件依賴
├── setup.py               # 環境安裝腳本
├── .env                   # 環境變數設定
├── .gitignore             # Git 忽略檔案
├── data/                  # 資料目錄
├── outputs/               # 輸出目錄
│   ├── aqi_data_*.csv     # 原始 AQI 資料
│   ├── aqi_distance_analysis_*.csv  # 距離分析結果
│   └── aqi_map_*.html     # 互動式地圖
└── README.md              # 專案說明
```

## 安裝與使用

### 1. 環境設定
```bash
# 安裝依賴套件
pip install -r requirements.txt

# 或使用安裝腳本
python setup.py
```

### 2. 設定 API Key
在 `.env` 檔案中設定：
```
MOENV_API_KEY=your_api_key_here
```

### 3. 執行程式
```bash
python aqi_monitor.py
```

### 4. 查看結果
- 在瀏覽器中開啟 `outputs/aqi_map_*.html` 查看互動式地圖
- 查看 `outputs/aqi_distance_analysis_*.csv` 了解距離分析結果

## 輸出檔案說明

### AQI 原始資料 (`aqi_data_*.csv`)
包含所有測站的完整 AQI 資訊

### 距離分析 (`aqi_distance_analysis_*.csv`)
- 測站名稱
- 所在縣市
- AQI 數值
- 經緯度座標
- 距離台北車站的距離（公里）

### 互動式地圖 (`aqi_map_*.html`)
- 可縮放、平移的地圖介面
- 點擊測站標記顯示詳細資訊
- 顏色編碼顯示 AQI 狀態

## 技術棧
- **Python 3.7+**
- **requests** - HTTP 請求
- **folium** - 地圖視覺化
- **pandas** - 資料處理
- **python-dotenv** - 環境變數管理

## API 資料來源
- 環境部開放平台 API (aqx_p_432)
- 即時空氣品質指標數據

## 開發資訊
- 開發時間：2026-02-25
- 測站數量：85 個
- 更新頻率：即時

## 授權
MIT License
