@echo off
chcp 65001 >nul
echo 正在启动 摄像头手势无键盘控制器 v1.4 ...
python "%~dp0gesture_demo.py"
pause
