#!/bin/bash
echo "========================================="
echo "启动物流仿真WEB服务器"
echo "========================================="

# 检查Python是否可用
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请确保Python3已安装"
    exit 1
fi

# 检查是否在正确的目录
if [ ! -f "../web_interface/web_server.py" ]; then
    echo "错误: 请在项目根目录运行此脚本"
    echo "当前目录: $(pwd)"
    echo "预期目录: projects/logistics-sim/scripts"
    exit 1
fi

# 切换到web_interface目录
cd "../web_interface" || exit 1

# 检查依赖
echo "检查依赖包..."
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Flask未安装，正在安装..."
    pip install flask flask-cors
else
    echo "Flask已安装"
fi

echo ""
echo "正在启动服务器..."
echo "按Ctrl+C停止服务器"
echo ""
echo "服务器地址: http://127.0.0.1:5000"
echo "API文档: http://127.0.0.1:5000/api/docs"
echo "状态页面: http://127.0.0.1:5000/api/status"
echo ""
echo "========================================="

# 启动WEB服务器
python3 web_server.py

if [ $? -ne 0 ]; then
    echo ""
    echo "服务器启动失败，请检查错误信息"
    exit 1
fi