"""
Minimal test with smaller quantities
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

print("Minimal Test - Small quantities")
print("=" * 40)

try:
    from src.core.simulator import run_simulation

    test_data = {
        "meta": {"sim_id": "minimal_test"},
        "network": {
            "nodes": [
                {"id": "A", "name": "Base", "capacity": 1000, "tags": ["hub"]},
                {"id": "B", "name": "Outpost", "capacity": 500, "tags": ["outpost"]}
            ],
            "edges": [
                {
                    "id": "AB",
                    "from": "A",
                    "to": "B",
                    "distance": 100,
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
                "capacity": 5,
                "fuel_consume": 0.3,
                "tags": ["transport"]
            }
        },
        "tasks": [
            {
                "id": "small_task",
                "type": "supply",
                "item": "ammo",
                "quantity": 3,
                "origin": "A",
                "destination": "B",
                "priority": 1
            }
        ],
        "global_modifiers": {
            "weather_factor": 1.0,
            "attrition_base": 0.0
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
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
