# GitHub 雲端備份設定指南

## 前置需求
1. 安裝 Git for Windows
2. 安裝 GitHub CLI (已安裝版本 2.87.2)

## 設定步驟

### 1. 安裝 Git
請前往 https://git-scm.com/download/win 下載並安裝 Git for Windows

### 2. 登入 GitHub CLI
```bash
gh auth login
```
按照提示選擇：
- What account do you want to log into? -> GitHub.com
- What is your preferred protocol? -> HTTPS
- Authenticate Git with your GitHub credentials? -> Yes
- How would you like to authenticate GitHub CLI? -> Paste an authentication token

### 3. 建立 GitHub 倉庫
```bash
gh repo create aqi-analysis --public --source=. --push
```

### 4. 手動備份方案（如果無法使用 GitHub CLI）
1. 前往 https://github.com/new
2. 倉庫名稱：`aqi-analysis`
3. 設定為公開
4. 不要初始化 README、.gitignore 或 license
5. 點擊 "Create repository"
6. 按照頁面指示推送現有程式碼

## Git 基本指令（安裝 Git 後使用）
```bash
# 初始化倉庫
git init

# 添加檔案
git add .

# 提交變更
git commit -m "Initial commit: AQI monitoring system with distance analysis"

# 添加遠端倉庫
git remote add origin https://github.com/Wen-Hui-Zhan/aqi-analysis.git

# 推送到 GitHub
git push -u origin main
```

## 注意事項
- `.env` 檔案已包含在 `.gitignore` 中，不會被推送到 GitHub
- `outputs/` 目錄中的檔案也會被忽略
- 只有原始程式碼會被備份到 GitHub
