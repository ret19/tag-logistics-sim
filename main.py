#!/usr/bin/env python3
"""
FOB物流仿真系统主入口
支持命令行模式和Python模块模式
"""

import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.simulator import main

if __name__ == "__main__":
    main()
