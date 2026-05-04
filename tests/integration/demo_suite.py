#!/usr/bin/env python3
"""
FOB物流仿真系统 - 演示套件
"""

import sys
import os
import time

# 添加src目录到Python路径
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

def print_section(title):
    print(f"\n{'='*60}")
    print(f"🎮 {title}")
    print(f"{'='*60}")

def demo_1_basic():
    """演示1: 基本运输"""
    print_section("基本运输演示")
    
    from core.simulator import run_simulation
    
    test_data = {
        "meta": {"sim_id": "demo1"},
        "network": {
            "nodes": [
                {"id": "base", "name": "基地", "type": "hub", "capacity": 5000},
                {"id": "front", "name": "前线", "type": "outpost", "capacity": 1000}
            ],
            "edges": [{
                "id": "road", "from": "base", "to": "front",
                "distance": 100, "condition": 0.8, "danger_level": 0.1,
                "blocked": False, "one_way": False
            }]
        },
        "inventory": {
            "base": {"supplies": {"ammo": 100}, "equipment": {"truck": 2}}
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 8, "fuel_consume": 0.3, "tags": ["运输"]}
        },
        "tasks": [{
            "id": "supply", "type": "supply", "item": "ammo",
            "quantity": 6, "origin": "base", "destination": "front", "priority": 1
        }],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }
    
    print("场景: 基地向前线运输弹药")
    result = run_simulation(test_data)
    task = result['task_results'][0]
    
    print(f"结果: {task['status']}")
    if task['status'] == 'completed':
        print(f"到达: {task['arrived_quantity']:.1f}, 耗时: {task['time_taken']:.2f}h")
        print(f"运力: {task['fleet_instance_used']}")
    
    return task['status'] == 'completed'

def demo_2_paths():
    """演示2: 路径选择"""
    print_section("路径选择演示")
    
    from core.simulator import run_simulation
    
    test_data = {
        "meta": {"sim_id": "demo2"},
        "network": {
            "nodes": [
                {"id": "A", "name": "起点", "type": "hub", "capacity": 5000},
                {"id": "B", "name": "中点", "type": "outpost", "capacity": 2000},
                {"id": "C", "name": "终点", "type": "village", "capacity": 1000}
            ],
            "edges": [
                {"id": "AC", "from": "A", "to": "C", "distance": 120, "condition": 0.5, "danger_level": 0.4},
                {"id": "AB", "from": "A", "to": "B", "distance": 70, "condition": 0.9, "danger_level": 0.1},
                {"id": "BC", "from": "B", "to": "C", "distance": 60, "condition": 0.8, "danger_level": 0.2}
            ]
        },
        "inventory": {
            "A": {"supplies": {"goods": 100}, "equipment": {"truck": 2}}
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 8, "fuel_consume": 0.3, "tags": ["运输"]}
        },
        "tasks": [{
            "id": "transport", "type": "supply", "item": "goods",
            "quantity": 5, "origin": "A", "destination": "C", "priority": 1
        }],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }
    
    print("可选路径:")
    print("1. A→C: 120km, 路况0.5, 危险0.4")
    print("2. A→B→C: 130km, 路况更好")
    
    result = run_simulation(test_data)
    task = result['task_results'][0]
    
    if task['status'] == 'completed':
        print(f"系统选择: {' → '.join(task['route'])}")
        print(f"权重分析: A→C = {120/0.5:.1f}, A→B→C = {70/0.9 + 60/0.8:.1f}")
    
    return task['status'] == 'completed'

def demo_3_priority():
    """演示3: 优先级"""
    print_section("优先级调度演示")
    
    from core.simulator import run_simulation
    
    test_data = {
        "meta": {"sim_id": "demo3"},
        "network": {
            "nodes": [
                {"id": "HQ", "name": "指挥部", "type": "hub", "capacity": 10000},
                {"id": "F1", "name": "前线1", "type": "outpost", "capacity": 2000},
                {"id": "F2", "name": "前线2", "type": "outpost", "capacity": 2000}
            ],
            "edges": [
                {"id": "road1", "from": "HQ", "to": "F1", "distance": 80, "condition": 0.8, "danger_level": 0.1},
                {"id": "road2", "from": "HQ", "to": "F2", "distance": 100, "condition": 0.7, "danger_level": 0.2}
            ]
        },
        "inventory": {
            "HQ": {
                "supplies": {"ammo": 200, "medical": 50, "fuel": 300},
                "equipment": {"truck": 2}  # 只有2辆卡车
            }
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 10, "fuel_consume": 0.4, "tags": ["运输"]}
        },
        "tasks": [
            {"id": "medical", "type": "supply", "item": "medical", "quantity": 8, "origin": "HQ", "destination": "F1", "priority": 3},
            {"id": "ammo", "type": "supply", "item": "ammo", "quantity": 12, "origin": "HQ", "destination": "F2", "priority": 2},
            {"id": "fuel", "type": "supply", "item": "fuel", "quantity": 15, "origin": "HQ", "destination": "F1", "priority": 1}
        ],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }
    
    print("有限运力下的任务竞争:")
    print("可用: 2辆卡车，需求: 3个任务")
    print("优先级: 医疗(3) > 弹药(2) > 燃料(1)")
    
    result = run_simulation(test_data)
    
    completed = sum(1 for t in result['task_results'] if t['status'] == 'completed')
    print(f"\n结果: 完成 {completed}/3 个任务")
    
    for task in result['task_results']:
        status = {'completed': '✅', 'failed': '❌', 'pending': '⏳'}.get(task['status'], '❓')
        print(f"  {status} {task['task_id']}: {task['status']}")
    
    return completed > 0

def main():
    print("="*60)
    print("🚀 FOB物流仿真系统 - 演示套件")
    print("="*60)
    
    # 检查环境
    try:
        import networkx, numpy, pydantic
        print("✅ 环境检查通过")
    except ImportError as e:
        print(f"❌ 环境错误: {e}")
        print("运行: pip install networkx numpy pydantic")
        return
    
    demos = [
        ("基本运输", demo_1_basic),
        ("路径选择", demo_2_paths),
        ("优先级调度", demo_3_priority)
    ]
    
    results = []
    for name, func in demos:
        try:
            results.append((name, func()))
        except Exception as e:
            print(f"❌ {name} 失败: {str(e)[:50]}...")
            results.append((name, False))
    
    print(f"\n{'='*60}")
    print("📊 总结:")
    success = sum(1 for _, result in results if result)
    print(f"通过: {success}/{len(results)} 个演示")
    
    if success == len(results):
        print("\n🎉 所有演示通过！")
    else:
        print("\n⚠️ 部分演示失败")

if __name__ == "__main__":
    main()
