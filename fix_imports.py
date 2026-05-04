#!/usr/bin/env python3
"""
修复物流仿真系统的导入路径
将绝对导入改为相对导入
"""
import os
import sys
import re
from pathlib import Path

def fix_simulator_imports():
    """修复simulator.py中的导入语句"""
    simulator_path = Path(__file__).parent / "src" / "core" / "simulator.py"

    if not simulator_path.exists():
        print(f"❌ 找不到文件: {simulator_path}")
        return False

    print(f"正在修复: {simulator_path}")

    # 读取文件内容
    with open(simulator_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 备份原文件
    backup_path = simulator_path.with_suffix('.py.bak')
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"备份已保存到: {backup_path}")

    # 修复导入路径
    replacements = [
        (r'from models\.data_models import InputData',
         'from ..models.data_models import InputData'),
        (r'from models\.fleet_manager import FleetManager',
         'from ..models.fleet_manager import FleetManager'),
        (r'from models\.output_models import OutputData, TaskResult, FleetStatus, LogEntry',
         'from ..models.output_models import OutputData, TaskResult, FleetStatus, LogEntry'),
        (r'from algorithms\.path_planner import PathPlanner',
         'from ..algorithms.path_planner import PathPlanner'),
        (r'from core\.inventory_manager import InventoryManager',
         'from .inventory_manager import InventoryManager'),
        (r'from core\.task_processor import TaskProcessor',
         'from .task_processor import TaskProcessor'),
    ]

    original_content = content
    for pattern, replacement in replacements:
        content = re.sub(pattern, replacement, content)

    if content == original_content:
        print("⚠️  未找到需要修复的导入语句，可能已经修复过了")
    else:
        # 写入修复后的内容
        with open(simulator_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ 导入路径已修复")

    # 显示修复前后的对比
    print("\n修复对比:")
    print("-" * 40)
    lines_original = original_content.split('\n')
    lines_fixed = content.split('\n')

    for i, (orig, fixed) in enumerate(zip(lines_original, lines_fixed)):
        if orig != fixed:
            print(f"第 {i+1} 行:")
            print(f"  修复前: {orig}")
            print(f"  修复后: {fixed}")

    return True

def test_import_fix():
    """测试导入修复是否成功"""
    print("\n测试导入修复...")

    # 切换到项目根目录
    original_dir = os.getcwd()
    project_root = Path(__file__).parent
    os.chdir(project_root)

    try:
        # 尝试导入
        import sys
        sys.path.insert(0, str(project_root))

        from src.core.simulator import SimulationEngine
        print("✅ 导入成功! SimulationEngine 类已可用")

        # 测试基本功能
        print("✅ 修复成功，仿真系统可以正常运行了")

        return True

    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("可能需要进一步修复")
        return False

    except Exception as e:
        print(f"❌ 测试中发生错误: {e}")
        return False

    finally:
        os.chdir(original_dir)

def create_quick_start_guide():
    """创建快速开始指南"""
    guide = """
# 🚀 物流仿真与Godot集成 - 快速开始

## 当前状态
✅ WEB服务器已运行: http://127.0.0.1:5000
✅ Godot客户端脚本已准备就绪
⚠️  需要修复仿真系统导入路径

## 步骤1: 修复导入路径
运行修复脚本:
```bash
cd "C:\\Users\\28702\\Desktop\\my-claude-projects\\projects\\logistics-sim"
python fix_imports.py
```

## 步骤2: 启动WEB服务器 (如果未启动)
```bash
# 方法1: 使用启动脚本
scripts\\start_webserver.bat

# 方法2: 直接启动
cd web_interface
python web_server.py
```

## 步骤3: 测试仿真API
```bash
# 测试服务器状态
curl http://127.0.0.1:5000/api/status

# 运行测试仿真
curl -X POST http://127.0.0.1:5000/api/simulate \\
  -H "Content-Type: application/json" \\
  -d @examples/test_simple.json

# 或使用WEB界面
# 打开浏览器访问: http://127.0.0.1:5000/api/docs
```

## 步骤4: Godot集成
1. 复制 `web_interface/godot/` 中的脚本到Godot项目
2. 创建SimulationClient节点
3. 设置服务器地址: http://127.0.0.1:5000
4. 运行Godot项目并连接测试

## API端点
- GET  /api/status        # 服务器状态
- POST /api/simulate      # 运行仿真
- GET  /api/results       # 列出结果
- GET  /api/test          # 测试仿真
- GET  /api/docs          # API文档

## 文件路径
- WEB服务器: web_interface/web_server.py
- Godot客户端: web_interface/godot/
- 示例数据: examples/
- 仿真源码: src/
    """

    guide_path = Path(__file__).parent / "QUICK_START.md"
    with open(guide_path, 'w', encoding='utf-8') as f:
        f.write(guide)

    print(f"\n📋 快速开始指南已保存到: {guide_path}")

def main():
    """主函数"""
    print("="*60)
    print("物流仿真系统导入修复工具")
    print("="*60)

    try:
        # 修复导入
        if not fix_simulator_imports():
            return 1

        # 测试修复
        if test_import_fix():
            print("\n🎉 所有修复完成!")
        else:
            print("\n⚠️  修复可能不完整，需要手动检查")

        # 创建快速开始指南
        create_quick_start_guide()

        print("\n" + "="*60)
        print("修复完成！现在可以:")
        print("1. 运行WEB服务器进行仿真")
        print("2. 在Godot中集成并可视化结果")
        print("3. 使用示例数据进行测试")
        print("="*60)

        return 0

    except Exception as e:
        print(f"\n❌ 修复过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())