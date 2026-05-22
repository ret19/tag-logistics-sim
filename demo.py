"""
独立演示：物流仿真引擎最小可运行示例

运行: PYTHONPATH=. python demo.py
"""

from src.core.simulator import run_simulation
import json


def demo():
    """构建一个简单的运输场景并运行仿真"""

    input_data = {
        "meta": {"sim_id": "demo_001"},
        "network": {
            "nodes": [
                {"id": "depot_A", "name": "中央仓库", "capacity": 10000,
                 "tags": ["hub", "military"]},
                {"id": "depot_B", "name": "前线哨站", "capacity": 3000,
                 "tags": ["outpost", "military"]},
                {"id": "depot_C", "name": "村庄", "capacity": 1000,
                 "tags": ["village", "civilian"]},
            ],
            "edges": [
                {"id": "road_AB", "from": "depot_A", "to": "depot_B",
                 "distance": 120, "blocked": False,
                 "tags": ["highway", "patrolled"]},
                {"id": "road_BC", "from": "depot_B", "to": "depot_C",
                 "distance": 60, "blocked": False,
                 "tags": ["dirt_road", "mountain"]},
            ]
        },
        "inventory": {
            "depot_A": {"supplies": {"ammo_762": 5000, "food": 2000},
                        "equipment": {"truck_m35": 3}},
            "depot_B": {"supplies": {}, "equipment": {}},
            "depot_C": {"supplies": {}, "equipment": {}},
        },
        "fleet_templates": {
            "truck_m35": {"speed": 60, "capacity": 5000,
                          "fuel_consume": 0.3, "tags": ["transport", "wheeled"]},
        },
        "tasks": [
            {"id": "task_001", "type": "supply", "item": "ammo_762",
             "quantity": 1000, "origin": "depot_A", "destination": "depot_C",
             "priority": 1},
        ],
        "global_modifiers": {"weather_factor": 0.9, "attrition_base": 0.02},
        "item_tags": {"ammo_762": ["ammo", "hazardous"]},
        # 可选：标签规则
        "rules": {
            "edge_modifiers": [
                {"id": "highway_speed", "condition": {"edge_tags": ["highway"]},
                 "effect": {"speed_multiplier": 1.3}},
                {"id": "mountain_slow_wheeled",
                 "condition": {"edge_tags": ["mountain"], "fleet_tags": ["wheeled"]},
                 "effect": {"speed_multiplier": 0.6}},
            ],
            "attrition_rules": [
                {"id": "hazardous_attrition", "condition": {"item_tags": ["hazardous"]},
                 "effect": {"extra_attrition": 0.03}},
            ],
            "movement_rules": [],
        }
    }

    result = run_simulation(input_data)

    print("=== 仿真结果 ===")
    print(f"状态: {result['meta']['status']}")
    print()

    for task in result.get("task_results", []):
        print(f"任务 {task['task_id']}: {task['status']}")
        print(f"  路径: {' → '.join(task.get('route', []))}")
        print(f"  耗时: {task.get('time_taken', 0):.1f} 小时")
        print(f"  到达量: {task.get('arrived_quantity', 0):.0f}")
        if task.get("loss_details"):
            ld = task["loss_details"]
            print(f"  损耗: {ld['attrition']:.0f} ({', '.join(ld['cause'])})")

    print()
    print("=== 更新后的库存 ===")
    for depot_id, depot_inv in result.get("updated_inventory", {}).items():
        supplies = depot_inv.get("supplies", {})
        if supplies:
            print(f"  {depot_id}: {supplies}")

    print()
    print("=== 日志 ===")
    for log in result.get("logs", []):
        print(f"  [{log['level']}] {log['msg']}")


if __name__ == "__main__":
    demo()
