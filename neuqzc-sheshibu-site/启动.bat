@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY=C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=py -3.12"

echo 正在启动 社会实践与志愿者部 站点...
start "" http://127.0.0.1:5000
%PY% app.py

echo.
echo 服务已停止。按任意键关闭窗口。
pause >nul
