#!/usr/bin/env python3
"""
環境安裝腳本
自動安裝所需的 Python 套件
"""

import subprocess
import sys
import os

def install_requirements():
    """安裝 requirements.txt 中的套件"""
    print("正在安裝所需的 Python 套件...")
    
    try:
        # 檢查 requirements.txt 是否存在
        if not os.path.exists('requirements.txt'):
            print("錯誤：找不到 requirements.txt 檔案")
            return False
        
        # 安裝套件
        result = subprocess.run([
            sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ 套件安裝成功！")
            print(result.stdout)
            return True
        else:
            print("❌ 套件安裝失敗：")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"安裝過程中發生錯誤：{e}")
        return False

def check_python_version():
    """檢查 Python 版本"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("❌ 錯誤：需要 Python 3.7 或更高版本")
        print(f"目前版本：{version.major}.{version.minor}.{version.micro}")
        return False
    else:
        print(f"✅ Python 版本檢查通過：{version.major}.{version.minor}.{version.micro}")
        return True

def main():
    """主程式"""
    print("=== AQI 監測程式環境安裝 ===")
    
    # 檢查 Python 版本
    if not check_python_version():
        return
    
    # 安裝套件
    if install_requirements():
        print("\n🎉 環境安裝完成！")
        print("\n使用方法：")
        print("1. 確保 .env 檔案中有正確的 MOENV_API_KEY")
        print("2. 執行：python aqi_monitor.py")
        print("3. 地圖將儲存到 outputs/ 資料夾中")
    else:
        print("\n❌ 環境安裝失敗，請檢查錯誤訊息")

if __name__ == "__main__":
    main()
