"""
Fixed test with correct tags
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

print("Logistics Simulation - Fixed Test")
print("=" * 50)

try:
    from src.core.simulator import run_simulation

    print("[OK] Modules imported")

    test_data = {
        "meta": {
            "sim_id": "fixed_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "Base", "capacity": 5000, "tags": ["hub"]},
                {"id": "outpost", "name": "Outpost", "capacity": 1000, "tags": ["outpost"]}
            ],
            "edges": [
                {
                    "id": "road_1",
                    "from": "base",
                    "to": "outpost",
                    "distance": 120,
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
                "tags": ["transport"]
            }
        },
        "tasks": [
            {
                "id": "test_supply",
                "type": "supply",
                "item": "ammo",
                "quantity": 4,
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

    print("\nRunning simulation...")
    result = run_simulation(test_data)

    print(f"\nSimulation status: {result['meta']['status']}")

    if result['task_results']:
        task_result = result['task_results'][0]
        print(f"Task: {task_result['task_id']}")
        print(f"Status: {task_result['status']}")
        print(f"Arrived: {task_result['arrived_quantity']:.1f}")
        print(f"Time: {task_result['time_taken']:.2f} hours")
        print(f"Route: {' -> '.join(task_result['route'])}")
        print(f"Fleet: {task_result['fleet_instance_used']}")

    print(f"\nLogs ({len(result.get('logs', []))}):")
    for log in result.get('logs', [])[:3]:
        print(f"  {log['level']}: {log['msg']}")

    if result['meta']['status'] in ['success', 'partial'] and result['task_results'][0]['status'] == 'completed':
        print("\n" + "=" * 50)
        print("TEST PASSED!")
    else:
        print("\n" + "=" * 50)
        print("TEST FAILED")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
