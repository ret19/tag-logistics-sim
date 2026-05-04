#!/usr/bin/env python3
"""
物流仿真与Godot集成的完整使用范例

演示从修复到运行到测试的完整流程
"""
import sys
import os
import json
import time
import subprocess
import threading
from pathlib import Path
import requests

def print_step(step_num, title):
    """打印步骤标题"""
    print(f"\n{'='*60}")
    print(f"📋 步骤 {step_num}: {title}")
    print(f"{'='*60}")

class LogisticsSimulationExample:
    """物流仿真示例类"""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.web_server_process = None
        self.base_url = "http://127.0.0.1:5000"

    def check_paths(self):
        """检查所有路径"""
        print_step(1, "检查文件路径")

        paths_to_check = [
            ("WEB服务器", "web_interface/web_server.py", True),
            ("配置文件", "web_interface/config.py", True),
            ("Godot客户端", "web_interface/godot/", True),
            ("示例数据", "examples/test_simple.json", True),
            ("仿真源码", "src/core/simulator.py", True),
            ("修复脚本", "fix_imports.py", True),
            ("启动脚本", "scripts/start_webserver.bat", True),
        ]

        all_ok = True
        for name, rel_path, should_exist in paths_to_check:
            abs_path = self.project_root / rel_path
            exists = abs_path.exists()
            status = "✅" if exists == should_exist else "❌"

            if exists:
                if abs_path.is_file():
                    size = abs_path.stat().st_size
                    print(f"{status} {name}: {rel_path} ({size} 字节)")
                else:
                    # 统计目录中的文件
                    files = list(abs_path.glob("*"))
                    print(f"{status} {name}: {rel_path} ({len(files)} 个文件)")
            else:
                print(f"{status} {name}: {rel_path} (不存在)")

            if exists != should_exist:
                all_ok = False

        return all_ok

    def fix_import_issues(self):
        """修复导入问题"""
        print_step(2, "修复仿真系统导入问题")

        # 检查simulator.py的导入
        simulator_path = self.project_root / "src" / "core" / "simulator.py"

        if not simulator_path.exists():
            print("❌ 找不到仿真引擎文件")
            return False

        with open(simulator_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 检查是否有导入问题
        import_patterns = [
            r'from models\.',
            r'from algorithms\.',
            r'from core\.inventory_manager',
        ]

        issues = []
        for pattern in import_patterns:
            if re.search(pattern, content):
                issues.append(pattern)

        if not issues:
            print("✅ 导入路径看起来正常")
            return True

        print("⚠️  检测到导入问题，开始修复...")

        # 运行修复脚本
        fix_script = self.project_root / "fix_imports.py"
        if fix_script.exists():
            print(f"运行修复脚本: {fix_script}")
            result = subprocess.run(
                [sys.executable, str(fix_script)],
                capture_output=True,
                text=True
            )
            print(result.stdout)
            if result.stderr:
                print("修复脚本错误:", result.stderr)
            return result.returncode == 0
        else:
            print("❌ 找不到修复脚本")
            return False

    def start_web_server(self):
        """启动WEB服务器"""
        print_step(3, "启动WEB服务器")

        server_dir = self.project_root / "web_interface"
        server_file = server_dir / "web_server.py"

        if not server_file.exists():
            print(f"❌ WEB服务器文件不存在: {server_file}")
            return False

        # 检查是否已经在运行
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=2)
            if response.status_code == 200:
                print("✅ WEB服务器已经在运行")
                return True
        except:
            pass

        print(f"启动服务器: {server_file}")

        # 切换到服务器目录
        original_dir = os.getcwd()
        os.chdir(server_dir)

        # 启动服务器进程
        self.web_server_process = subprocess.Popen(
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

        # 测试连接
        try:
            response = requests.get(f"{self.base_url}/api/status", timeout=5)
            if response.status_code == 200:
                print("✅ WEB服务器启动成功")
                data = response.json()
                print(f"   地址: {self.base_url}")
                print(f"   状态: {data.get('status', 'unknown')}")
                print(f"   时间: {data.get('server_time', 'unknown')}")
                return True
            else:
                print(f"❌ 服务器响应异常: HTTP {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 无法连接到服务器: {e}")
            return False

    def test_api_endpoints(self):
        """测试API端点"""
        print_step(4, "测试API端点")

        endpoints = [
            ("GET", "/api/status", "服务器状态"),
            ("GET", "/api/docs", "API文档"),
            ("GET", "/api/test", "测试仿真"),
        ]

        all_ok = True
        for method, endpoint, description in endpoints:
            url = f"{self.base_url}{endpoint}"

            try:
                if method == "GET":
                    response = requests.get(url, timeout=5)
                else:
                    continue

                status = "✅" if response.status_code == 200 else "❌"
                print(f"{status} {method} {endpoint}: {description}")
                print(f"   状态码: {response.status_code}")

                if response.status_code != 200:
                    all_ok = False
                    print(f"   错误: {response.text[:100]}...")

            except Exception as e:
                print(f"❌ {method} {endpoint}: 请求失败 - {e}")
                all_ok = False

        return all_ok

    def run_simulation_example(self):
        """运行仿真示例"""
        print_step(5, "运行仿真示例")

        example_file = self.project_root / "examples" / "test_simple.json"

        if not example_file.exists():
            print(f"❌ 找不到示例文件: {example_file}")
            return False

        try:
            # 加载示例数据
            with open(example_file, 'r', encoding='utf-8') as f:
                example_data = json.load(f)

            print(f"✅ 加载示例数据: {example_file.name}")
            print(f"   任务数量: {len(example_data.get('tasks', []))}")
            print(f"   网络节点: {len(example_data.get('network', {}).get('nodes', []))}")

            # 修改sim_id避免重复
            if 'meta' not in example_data:
                example_data['meta'] = {}
            example_data['meta']['sim_id'] = f"example_{int(time.time())}"

            print("发送仿真请求...")

            # 发送仿真请求
            response = requests.post(
                f"{self.base_url}/api/simulate",
                json=example_data,
                timeout=30
            )

            print(f"响应状态: HTTP {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                status = result.get('status', 'unknown')
                sim_id = result.get('sim_id', 'unknown')

                print(f"✅ 仿真请求成功")
                print(f"   仿真ID: {sim_id}")
                print(f"   状态: {status}")

                if status == 'success':
                    data = result.get('data', {})
                    task_results = data.get('task_results', [])

                    print(f"🎉 仿真成功!")
                    print(f"   任务结果: {len(task_results)} 个")

                    # 显示任务详情
                    for i, task in enumerate(task_results[:5]):  # 最多显示5个
                        print(f"     {i+1}. {task.get('task_id')}: {task.get('status')}")
                        if task.get('route'):
                            print(f"        路径: {' -> '.join(task.get('route', []))}")

                    return True
                else:
                    error_msg = result.get('error', '未知错误')
                    print(f"⚠️  仿真执行错误: {error_msg[:200]}...")
                    return False

            else:
                print(f"❌ 仿真请求失败: {response.text[:200]}...")
                return False

        except requests.exceptions.Timeout:
            print("❌ 仿真请求超时（30秒）")
            return False
        except Exception as e:
            print(f"❌ 运行仿真示例失败: {e}")
            return False

    def demonstrate_godot_integration(self):
        """演示Godot集成"""
        print_step(6, "Godot集成演示")

        godot_dir = self.project_root / "web_interface" / "godot"

        if not godot_dir.exists():
            print("❌ 找不到Godot客户端目录")
            return False

        print("✅ Godot客户端脚本已准备就绪:")

        # 列出所有.gd文件
        gd_files = list(godot_dir.glob("*.gd"))
        for gd_file in sorted(gd_files):
            file_size = gd_file.stat().st_size
            print(f"   📄 {gd_file.name} ({file_size} 字节)")

        print("\n🔥 Godot集成步骤:")
        print("  1. 创建新的Godot项目或使用现有项目")
        print("  2. 将上述.gd文件复制到Godot项目的scripts/目录")
        print("  3. 在Godot中创建以下节点结构:")
        print("""
        Control (SimulationUI)
        ├── SimulationClient (LogisticsSimulationClient)
        ├── NetworkView (LogisticsNetworkView)
        ├── Panel
        │   ├── Button (连接服务器)
        │   ├── Button (运行测试)
        │   ├── TextEdit (输入编辑器)
        │   └── RichTextLabel (结果显示)
        └── Dialog (错误提示)
        """)
        print("  4. 配置服务器地址:", self.base_url)
        print("  5. 运行Godot项目并测试连接")

        # 生成Godot测试代码
        gd_test_code = f"""
# Godot测试代码 (GDScript)
extends Control

var simulation_client = null

func _ready():
    # 创建仿真客户端
    simulation_client = load("res://scripts/SimulationClient.gd").new()
    add_child(simulation_client)

    # 配置服务器
    simulation_client.server_address = "{self.base_url.split('://')[1].split(':')[0]}"
    simulation_client.server_port = {self.base_url.split(':')[-1]}

    # 连接信号
    simulation_client.simulation_completed.connect(_on_simulation_completed)
    simulation_client.simulation_error.connect(_on_simulation_error)

    # 测试连接
    simulation_client.check_server_connection()

func _on_simulation_completed(sim_id: String, result: Dictionary):
    print("仿真完成:", sim_id)
    print("任务结果:", result.get('task_results', []))

func _on_simulation_error(error_message: String):
    print("仿真错误:", error_message)
"""

        test_code_file = self.project_root / "godot_test_example.gd"
        with open(test_code_file, 'w', encoding='utf-8') as f:
            f.write(gd_test_code)

        print(f"\n💡 Godot测试代码已保存到: {test_code_file}")

        return True

    def cleanup(self):
        """清理资源"""
        if self.web_server_process:
            print("\n🛑 停止WEB服务器...")
            self.web_server_process.terminate()
            try:
                self.web_server_process.wait(timeout=5)
                print("✅ 服务器已停止")
            except subprocess.TimeoutExpired:
                print("⚠️  服务器停止超时，强制终止")
                self.web_server_process.kill()

    def run(self):
        """运行完整示例"""
        print("="*60)
        print("物流仿真与Godot集成 - 完整使用范例")
        print("="*60)

        try:
            # 步骤1: 检查路径
            if not self.check_paths():
                print("\n❌ 文件路径检查失败，请检查项目结构")
                return 1

            # 步骤2: 修复导入
            if not self.fix_import_issues():
                print("\n❌ 导入修复失败")
                return 1

            # 步骤3: 启动WEB服务器
            if not self.start_web_server():
                print("\n❌ 服务器启动失败")
                return 1

            # 步骤4: 测试API
            if not self.test_api_endpoints():
                print("\n⚠️  API测试有失败的项目")

            # 步骤5: 运行仿真示例
            print("\n" + "="*60)
            run_sim = input("运行仿真示例吗？(y/n): ").strip().lower()
            if run_sim in ['y', 'yes', '是']:
                self.run_simulation_example()
            else:
                print("跳过仿真示例")

            # 步骤6: 演示Godot集成
            self.demonstrate_godot_integration()

            # 总结
            print("\n" + "="*60)
            print("🎉 范例演示完成!")
            print("="*60)
            print("\n📋 下一步操作:")
            print("1. 修复仿真导入问题 (如有需要)")
            print("2. 确保WEB服务器运行中")
            print("3. 在Godot中集成客户端脚本")
            print("4. 运行Godot项目进行可视化")
            print("\n🔗 可用资源:")
            print(f"   服务器状态: {self.base_url}/api/status")
            print(f"   API文档: {self.base_url}/api/docs")
            print(f"   示例数据: examples/test_simple.json")
            print(f"   Godot脚本: web_interface/godot/")

            # 询问是否清理
            print("\n" + "="*60)
            cleanup = input("停止WEB服务器吗？(y/n): ").strip().lower()
            if cleanup in ['y', 'yes', '是']:
                self.cleanup()
            else:
                print("WEB服务器保持运行")

            return 0

        except KeyboardInterrupt:
            print("\n\n⏹️  范例被用户中断")
            self.cleanup()
            return 0
        except Exception as e:
            print(f"\n❌ 范例运行失败: {e}")
            import traceback
            traceback.print_exc()
            self.cleanup()
            return 1

# 添加缺失的导入
import re

if __name__ == "__main__":
    example = LogisticsSimulationExample()
    sys.exit(example.run())