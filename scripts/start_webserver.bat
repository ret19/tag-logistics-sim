@echo off
echo =========================================
echo 启动物流仿真WEB服务器
echo =========================================

REM 检查Python是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请确保Python已安装并添加到PATH
    pause
    exit /b 1
)

REM 检查是否在正确的目录
if not exist "..\web_interface\web_server.py" (
    echo 错误: 请在项目根目录运行此脚本
    echo 当前目录: %CD%
    echo 预期目录: projects\logistics-sim\scripts
    pause
    exit /b 1
)

REM 切换到web_interface目录
cd /d "..\web_interface"

REM 检查依赖
echo 检查依赖包...
python -c "import flask" 2>nul
if errorlevel 1 (
    echo Flask未安装，正在安装...
    pip install flask flask-cors
) else (
    echo Flask已安装
)

echo.
echo 正在启动服务器...
echo 按Ctrl+C停止服务器
echo.
echo 服务器地址: http://127.0.0.1:5000
echo API文档: http://127.0.0.1:5000/api/docs
echo 状态页面: http://127.0.0.1:5000/api/status
echo.

REM 启动WEB服务器
python web_server.py

if errorlevel 1 (
    echo.
    echo 服务器启动失败，请检查错误信息
    pause
    exit /b 1
)