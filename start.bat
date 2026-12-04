@echo off
chcp 65001 >nul
cd /d "%~dp0"
python run.py %*
if errorlevel 1 (
  echo 실행에 실패했습니다. Python 3.8 이상이 설치되어 있는지 확인하세요.
  pause
)
