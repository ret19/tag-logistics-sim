"""
End-to-end test for the logistics simulation system
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

print("Logistics Simulation System - E2E Test")
print("=" * 50)

try:
    from src.core.simulator import run_simulation

    # Create test data
    test_data = {
        "meta": {
            "sim_id": "e2e_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "Main Base", "capacity": 5000, "tags": ["hub"]},
                {"id": "outpost", "name": "Forward Outpost", "capacity": 1000, "tags": ["outpost"]}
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

    print("1. Running simulation...")
    result = run_simulation(test_data)

    print(f"2. Simulation status: {result['meta']['status']}")
    print(f"3. Task results count: {len(result['task_results'])}")

    if result['task_results']:
        task_result = result['task_results'][0]
        print(f"4. Task status: {task_result['status']}")
        print(f"5. Arrived quantity: {task_result['arrived_quantity']:.1f}")
        print(f"6. Time taken: {task_result['time_taken']:.2f} hours")
        print(f"7. Route: {' -> '.join(task_result['route'])}")

        # Verify inventory updates
        if 'base' in result['updated_inventory']:
            base_ammo = result['updated_inventory']['base'].get('supplies', {}).get('ammo', 0)
            print(f"8. Base remaining ammo: {base_ammo:.1f}")

        if 'outpost' in result['updated_inventory']:
            outpost_ammo = result['updated_inventory']['outpost'].get('supplies', {}).get('ammo', 0)
            print(f"9. Outpost received ammo: {outpost_ammo:.1f}")

    print(f"10. Log count: {len(result.get('logs', []))}")

    # Verify key results
    assert result['meta']['status'] in ['success', 'partial'], "Simulation should succeed"
    assert len(result['task_results']) == 1, "Should have one task result"
    assert result['task_results'][0]['status'] == 'completed', "Task should complete"
    assert result['task_results'][0]['arrived_quantity'] > 0, "Should have arrived quantity"

    print("\n" + "=" * 50)
    print("E2E test PASSED!")

except Exception as e:
    print(f"\nTest failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
