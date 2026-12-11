@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PY=C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe
if not exist "%PY%" set PY=py -3.12

echo ========================================
echo  1/2  导出静态站到 dist\
echo ========================================
"%PY%" export_static.py
if errorlevel 1 (
  echo.
  echo 导出失败：请确认 Python 环境已安装 Flask（requirements.txt）。
  pause
  exit /b 1
)

echo.
echo ========================================
echo  2/2  上传到 Cloudflare Pages
echo ========================================
call npx --yes wrangler pages deploy dist --project-name=neuqzc-sheshibu --commit-dirty=true
if errorlevel 1 (
  echo.
  echo 上传失败：首次使用请先执行  npx wrangler login
)

echo.
pause
