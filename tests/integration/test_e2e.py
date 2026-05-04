import json
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

print("FOB物流仿真系统端到端测试")
print("=" * 50)

try:
    from core.simulator import run_simulation
    
    # 创建测试数据
    test_data = {
        "meta": {
            "sim_id": "e2e_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "Main Base", "type": "hub", "capacity": 5000},
                {"id": "outpost", "name": "Forward Outpost", "type": "outpost", "capacity": 1000}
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
                "supplies": {"ammo": 1000, "fuel": 5000},
                "equipment": {"truck": 2}
            },
            "outpost": {
                "supplies": {"ammo": 100, "fuel": 1000},
                "equipment": {}
            }
        },
        "fleet_templates": {
            "truck": {
                "speed": 60,
                "capacity": 5,
                "fuel_consume": 0.3,
                "tags": ["transport"]
            }
        },
        "tasks": [
            {
                "id": "supply_mission",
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
    
    print("1. 运行仿真...")
    result = run_simulation(test_data)
    
    print(f"2. 仿真状态: {result['meta']['status']}")
    print(f"3. 任务结果数量: {len(result['task_results'])}")
    
    if result['task_results']:
        task_result = result['task_results'][0]
        print(f"4. 任务状态: {task_result['status']}")
        print(f"5. 到达数量: {task_result['arrived_quantity']:.1f}")
        print(f"6. 耗时: {task_result['time_taken']:.2f}小时")
        print(f"7. 路径: {' -> '.join(task_result['route'])}")
        
        # 验证库存更新
        if 'base' in result['updated_inventory']:
            base_ammo = result['updated_inventory']['base'].get('supplies', {}).get('ammo', 0)
            print(f"8. 基地剩余弹药: {base_ammo:.1f}")
        
        if 'outpost' in result['updated_inventory']:
            outpost_ammo = result['updated_inventory']['outpost'].get('supplies', {}).get('ammo', 0)
            print(f"9. 前哨接收弹药: {outpost_ammo:.1f}")
    
    print(f"10. 日志数量: {len(result.get('logs', []))}")
    
    # 验证关键结果
    assert result['meta']['status'] in ['success', 'partial'], "仿真应该成功"
    assert len(result['task_results']) == 1, "应该有一个任务结果"
    assert result['task_results'][0]['status'] == 'completed', "任务应该完成"
    assert result['task_results'][0]['arrived_quantity'] > 0, "应该有物资到达"
    
    print("\n" + "=" * 50)
    print("端到端测试通过！")
    
except Exception as e:
    print(f"\n测试失败: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
