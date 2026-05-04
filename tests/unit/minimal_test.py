"""
Minimal test with smaller quantities
"""

import sys
import os

src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

print("Minimal Test - Small quantities")
print("=" * 40)

try:
    from core.simulator import run_simulation
    
    # Test with VERY small quantity that fits in truck capacity
    test_data = {
        "meta": {"sim_id": "minimal_test"},
        "network": {
            "nodes": [
                {"id": "A", "name": "Base", "type": "hub", "capacity": 1000},
                {"id": "B", "name": "Outpost", "type": "outpost", "capacity": 500}
            ],
            "edges": [
                {
                    "id": "AB",
                    "from": "A",
                    "to": "B",
                    "distance": 100,
                    "condition": 1.0,  # Perfect condition
                    "danger_level": 0.0,
                    "blocked": False,
                    "one_way": False
                }
            ]
        },
        "inventory": {
            "A": {
                "supplies": {"ammo": 100},
                "equipment": {"truck": 1}
            }
        },
        "fleet_templates": {
            "truck": {
                "speed": 60,
                "capacity": 5,  # Truck capacity is 5
                "fuel_consume": 0.3,
                "tags": ["运输"]
            }
        },
        "tasks": [
            {
                "id": "small_task",
                "type": "supply",
                "item": "ammo",
                "quantity": 3,  # SMALL quantity that fits in truck
                "origin": "A",
                "destination": "B",
                "priority": 1
            }
        ],
        "global_modifiers": {
            "weather_factor": 1.0,
            "attrition_base": 0.0  # No attrition for testing
        }
    }
    
    print("Running minimal simulation...")
    result = run_simulation(test_data)
    
    print(f"\nStatus: {result['meta']['status']}")
    
    if result['task_results']:
        tr = result['task_results'][0]
        print(f"Task: {tr['task_id']}")
        print(f"Task status: {tr['status']}")
        print(f"Arrived: {tr['arrived_quantity']}")
        print(f"Route: {tr['route']}")
        print(f"Fleet: {tr['fleet_instance_used']}")
    
    print(f"\nLogs:")
    for log in result.get('logs', []):
        print(f"  {log['level']}: {log['msg']}")
    
    # Check inventory
    print(f"\nInventory at A: {result['updated_inventory'].get('A', {}).get('supplies', {})}")
    print(f"Inventory at B: {result['updated_inventory'].get('B', {}).get('supplies', {})}")
    
except Exception as e:
    print(f"Error: {str(e)}")
    import traceback
    traceback.print_exc()
