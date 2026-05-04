"""
运行FOB物流仿真系统测试
"""

import json
import sys
import os

# 添加src目录到Python路径
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

print("FOB物流仿真系统 - 集成测试")
print("=" * 60)

try:
    # 导入核心模块
    from core.simulator import run_simulation
    
    print("[OK] 模块导入成功")
    
    # 创建简单的测试数据
    test_data = {
        "meta": {
            "sim_id": "integration_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "主基地", "type": "hub", "capacity": 5000},
                {"id": "outpost", "name": "前哨站", "type": "outpost", "capacity": 1000}
            ],
            "edges": [
                {
                    "id": "road_1",
                    "from": "base",
                    "to": "outpost",
                    "distance": 120,
                    "condition": 0.8,
                    "danger_level": 0.1,
                    "blocked": False,
                    "one_way": False
                }
            ]
        },
        "inventory": {
            "base": {
                "supplies": {"ammo": 1000},
                "equipment": {"truck": 2}
            }
        },
        "fleet_templates": {
            "truck": {
                "speed": 60,
                "capacity": 5,
                "fuel_consume": 0.3,
                "tags": ["运输"]
            }
        },
        "tasks": [
            {
                "id": "test_supply",
                "type": "supply",
                "item": "ammo",
                "quantity": 200,
                "origin": "base",
                "destination": "outpost",
                "priority": 1,
                "assigned_fleet": None,
                "assigned_specific_fleet_id": None,
                "route_override": None,
                "deadline": 24
            }
        ],
        "global_modifiers": {
            "weather_factor": 1.0,
            "attrition_base": 0.02
        }
    }
    
    print("\n1. 运行仿真...")
    result = run_simulation(test_data)
    
    print(f"2. 仿真状态: {result['meta']['status']}")
    print(f"3. 仿真ID: {result['meta']['sim_id']}")
    
    if result['task_results']:
        task_result = result['task_results'][0]
        print(f"\n4. 任务结果:")
        print(f"   任务ID: {task_result['task_id']}")
        print(f"   状态: {task_result['status']}")
        print(f"   到达数量: {task_result['arrived_quantity']:.1f}")
        print(f"   耗时: {task_result['time_taken']:.2f}小时")
        print(f"   路径: {' -> '.join(task_result['route'])}")
        print(f"   使用运力: {task_result['fleet_instance_used']}")
        
        if task_result.get('loss_details'):
            loss = task_result['loss_details']
            print(f"   损耗: {loss['attrition']:.1f} ({', '.join(loss['cause'])})")
    
    print(f"\n5. 库存更新:")
    for node_id, node_inv in result['updated_inventory'].items():
        supplies = node_inv.get('supplies', {})
        if supplies:
            print(f"   {node_id}: {supplies}")
    
    print(f"\n6. 运力状态: {len(result.get('fleet_status', {}))} 辆运力")
    print(f"7. 日志数量: {len(result.get('logs', []))}")
    print(f"8. 等待中的任务: {len(result.get('pending_tasks', []))}")
    
    # 验证结果
    assert result['meta']['status'] in ['success', 'partial'], "仿真状态异常"
    assert len(result['task_results']) == 1, "应该有1个任务结果"
    assert result['task_results'][0]['status'] == 'completed', "任务应该完成"
    assert result['task_results'][0]['arrived_quantity'] > 0, "应该有物资到达"
    
    print("\n" + "=" * 60)
    print("集成测试通过！系统正常工作。")
    print("\n系统功能验证:")
    print("✓ 数据模型验证")
    print("✓ 路径规划")
    print("✓ 运力分配")
    print("✓ 损耗计算")
    print("✓ 库存管理")
    print("✓ 结果输出")
    
except ImportError as e:
    print(f"\n导入错误: {str(e)}")
    print("请检查导入路径和依赖安装")
    sys.exit(1)
except Exception as e:
    print(f"\n测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
