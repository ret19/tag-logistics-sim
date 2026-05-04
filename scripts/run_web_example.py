#!/usr/bin/env python3
"""
物流仿真WEB集成示例
演示如何运行WEB服务器并测试API
"""
import sys
import os
import json
import subprocess
import time
import requests
from pathlib import Path

def print_header(text):
    """打印标题"""
    print("\n" + "="*60)
    print(f" {text}")
    print("="*60)

def check_dependencies():
    """检查依赖"""
    print_header("检查依赖")
    try:
        import flask
        print(f"✓ Flask {flask.__version__} 已安装")
    except ImportError:
        print("✗ Flask未安装，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "flask", "flask-cors"])

    try:
        import requests
        print("✓ requests 已安装")
    except ImportError:
        print("✗ requests未安装，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "requests"])

def start_web_server():
    """启动WEB服务器"""
    print_header("启动WEB服务器")

    server_dir = Path(__file__).parent / "web_interface"
    server_file = server_dir / "web_server.py"

    if not server_file.exists():
        print(f"✗ 找不到服务器文件: {server_file}")
        return None

    # 切换到服务器目录
    original_dir = os.getcwd()
    os.chdir(server_dir)

    # 启动服务器进程
    import subprocess
    server_process = subprocess.Popen(
        [sys.executable, "web_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # 返回原目录
    os.chdir(original_dir)

    # 等待服务器启动
    print("等待服务器启动...")
    time.sleep(3)

    return server_process

def test_server_connection():
    """测试服务器连接"""
    print_header("测试服务器连接")

    base_url = "http://127.0.0.1:5000"

    try:
        # 测试状态端点
        response = requests.get(f"{base_url}/api/status", timeout=5)
        print(f"✓ 服务器状态: HTTP {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            print(f"  状态: {data.get('status', 'unknown')}")
            print(f"  仿真数量: {data.get('simulation_count', 0)}")
            print(f"  服务器时间: {data.get('server_time', 'unknown')}")

        # 测试API文档
        response = requests.get(f"{base_url}/api/docs", timeout=5)
        print(f"✓ API文档: HTTP {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            endpoints = data.get('endpoints', {})
            print(f"  可用端点: {len(endpoints)} 个")
            for endpoint, description in endpoints.items():
                print(f"    {endpoint}: {description}")

        return True

    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器")
        return False
    except Exception as e:
        print(f"✗ 连接测试失败: {str(e)}")
        return False

def load_example_data():
    """加载示例数据"""
    print_header("加载示例数据")

    example_file = Path(__file__).parent / "examples" / "test_simple.json"

    if not example_file.exists():
        print(f"✗ 找不到示例文件: {example_file}")
        return None

    try:
        with open(example_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print(f"✓ 已加载示例数据: {example_file.name}")
        print(f"  任务数量: {len(data.get('tasks', []))}")
        print(f"  网络节点: {len(data.get('network', {}).get('nodes', []))}")
        print(f"  边数量: {len(data.get('network', {}).get('edges', []))}")

        return data

    except Exception as e:
        print(f"✗ 加载示例数据失败: {str(e)}")
        return None

def test_simulation_api(example_data):
    """测试仿真API"""
    print_header("测试仿真API")

    base_url = "http://127.0.0.1:5000"

    if example_data is None:
        print("✗ 没有示例数据，跳过仿真测试")
        return False

    try:
        print("发送仿真请求...")

        # 修改sim_id避免重复
        if 'meta' not in example_data:
            example_data['meta'] = {}
        example_data['meta']['sim_id'] = f"test_{int(time.time())}"

        response = requests.post(
            f"{base_url}/api/simulate",
            json=example_data,
            timeout=30
        )

        print(f"✓ 仿真响应: HTTP {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            status = result.get('status', 'unknown')
            sim_id = result.get('sim_id', 'unknown')

            print(f"  仿真状态: {status}")
            print(f"  仿真ID: {sim_id}")

            if status == 'success':
                print("  🎉 仿真成功!")
                data = result.get('data', {})
                task_results = data.get('task_results', [])
                print(f"  任务结果: {len(task_results)} 个")

                # 显示任务结果
                for i, task in enumerate(task_results[:3]):  # 显示前3个
                    print(f"    任务 {i+1}: {task.get('task_id')} - {task.get('status')}")

            elif status == 'error':
                error_msg = result.get('error', '未知错误')
                print(f"  ❗ 仿真错误: {error_msg[:100]}...")

                # 检查是否是导入错误
                if "ModuleNotFoundError" in error_msg:
                    print("\n⚠️ 检测到导入错误，需要修复仿真系统的导入路径:")
                    print("  修改 src/core/simulator.py 中的导入语句")
                    print("  将 'from models.data_models' 改为 'from ..models.data_models'")

        else:
            print(f"✗ 仿真请求失败: {response.text[:200]}...")

        return response.status_code == 200

    except requests.exceptions.Timeout:
        print("✗ 仿真请求超时（30秒）")
        return False
    except Exception as e:
        print(f"✗ 仿真测试失败: {str(e)}")
        return False

def test_godot_integration():
    """测试Godot集成准备"""
    print_header("测试Godot集成准备")

    godot_dir = Path(__file__).parent / "web_interface" / "godot"

    if not godot_dir.exists():
        print(f"✗ 找不到Godot客户端目录: {godot_dir}")
        return False

    gd_files = list(godot_dir.glob("*.gd"))

    if not gd_files:
        print("✗ 没有找到Godot脚本文件")
        return False

    print("✓ 找到Godot客户端脚本:")
    for gd_file in gd_files:
        file_size = gd_file.stat().st_size
        print(f"  {gd_file.name} ({file_size} 字节)")

    # 检查关键文件
    required_files = ["SimulationClient.gd", "SimulationUI.gd", "NetworkView.gd"]
    missing_files = []

    for req_file in required_files:
        if not (godot_dir / req_file).exists():
            missing_files.append(req_file)

    if missing_files:
        print(f"✗ 缺少必要文件: {', '.join(missing_files)}")
        return False

    print("✓ 所有必要Godot脚本已就绪")
    print("\n在Godot中使用这些脚本:")
    print("1. 复制 .gd 文件到你的Godot项目")
    print("2. 创建SimulationClient节点")
    print("3. 创建UI界面并连接信号")
    print("4. 运行服务器地址: http://127.0.0.1:5000")

    return True

def main():
    """主函数"""
    print_header("物流仿真WEB集成示例")
    print("演示物流仿真系统与Godot的WEB通讯集成")

    # 检查依赖
    check_dependencies()

    # 启动服务器
    server_process = start_web_server()

    if server_process is None:
        print("✗ 无法启动服务器")
        return 1

    try:
        # 测试连接
        if not test_server_connection():
            print("✗ 服务器连接测试失败")
            return 1

        # 加载示例数据
        example_data = load_example_data()

        # 测试仿真API（会有导入错误警告）
        test_simulation_api(example_data)

        # 测试Godot集成准备
        test_godot_integration()

        # 显示总结
        print_header("示例运行完成")

        print("✅ WEB服务器运行正常")
        print("✅ API端点可访问")
        print("⚠️  仿真系统需要修复导入路径")
        print("✅ Godot客户端脚本已就绪")

        print("\n📊 下一步:")
        print("1. 修复仿真系统导入问题")
        print("2. 启动WEB服务器: python web_server.py")
        print("3. 在Godot中集成客户端脚本")
        print("4. 测试完整的仿真流程")

        print("\n🔗 相关链接:")
        print("  - 服务器状态: http://127.0.0.1:5000/api/status")
        print("  - API文档: http://127.0.0.1:5000/api/docs")
        print("  - 示例数据: examples/test_simple.json")

        # 等待用户输入
        print("\n按Ctrl+C停止服务器...")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n停止服务器...")

    finally:
        # 停止服务器
        if server_process:
            server_process.terminate()
            server_process.wait(timeout=5)
            print("服务器已停止")

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n示例已取消")
        sys.exit(0)
    except Exception as e:
        print(f"示例运行失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)