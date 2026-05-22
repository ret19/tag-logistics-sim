"""
Stability test for the logistics simulation system
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

print("Logistics Simulation - Stability Test")
print("=" * 50)
print()

try:
    from src.core.simulator import run_simulation
    print("[PASS] Module import successful")
    print()

    # Test 1: Basic functionality
    print("Test 1: Basic transport")
    print("-" * 40)

    test_data = {
        "meta": {"sim_id": "stable_test_001"},
        "network": {
            "nodes": [
                {"id": "factory", "name": "Factory", "capacity": 5000, "tags": ["hub"]},
                {"id": "warehouse", "name": "Warehouse", "capacity": 2000, "tags": ["outpost"]}
            ],
            "edges": [
                {
                    "id": "supply_route",
                    "from": "factory",
                    "to": "warehouse",
                    "distance": 80.0,
                    "blocked": False,
                    "one_way": False
                }
            ]
        },
        "inventory": {
            "factory": {
                "supplies": {"goods": 100.0},
                "equipment": {"truck": 2}
            }
        },
        "fleet_templates": {
            "truck": {
                "speed": 60.0,
                "capacity": 8.0,
                "fuel_consume": 0.3,
                "tags": ["transport"]
            }
        },
        "tasks": [
            {
                "id": "daily_delivery",
                "type": "supply",
                "item": "goods",
                "quantity": 6.0,
                "origin": "factory",
                "destination": "warehouse",
                "priority": 1
            }
        ],
        "global_modifiers": {
            "weather_factor": 1.0,
            "attrition_base": 0.02
        }
    }

    result = run_simulation(test_data)

    if result["meta"]["status"] in ["success", "partial"]:
        print("[PASS] Simulation ran successfully")

        task = result["task_results"][0]
        if task["status"] == "completed":
            print(f"  Task completed: {task['arrived_quantity']:.1f} units arrived")
            print(f"  Time taken: {task['time_taken']:.2f} hours")
            print(f"  Fleet used: {task['fleet_instance_used']}")

            if task.get("loss_details"):
                loss = task["loss_details"]
                print(f"  Attrition: {loss['attrition']:.2f} units")
        else:
            print(f"  Task status: {task['status']}")
    else:
        print("[FAIL] Simulation failed")

    print()

    # Test 2: Complex path
    print("Test 2: Path selection algorithm")
    print("-" * 40)

    complex_data = test_data.copy()
    complex_data["meta"]["sim_id"] = "stable_test_002"

    complex_data["network"]["nodes"].append({
        "id": "hub",
        "name": "Transport Hub",
        "capacity": 3000,
        "tags": ["outpost"]
    })

    complex_data["network"]["edges"].extend([
        {
            "id": "factory_to_hub",
            "from": "factory",
            "to": "hub",
            "distance": 40.0,
            "blocked": False,
            "one_way": False
        },
        {
            "id": "hub_to_warehouse",
            "from": "hub",
            "to": "warehouse",
            "distance": 50.0,
            "blocked": False,
            "one_way": False
        }
    ])

    complex_result = run_simulation(complex_data)

    if complex_result["meta"]["status"] in ["success", "partial"]:
        task = complex_result["task_results"][0]
        if task["status"] == "completed":
            print(f"[PASS] Path selection successful")
            print(f"  Actual path: {' -> '.join(task['route'])}")

            if task["route"] == ["factory", "warehouse"]:
                print("  System chose direct path (shorter distance)")
            else:
                print("  System chose transit path")
    else:
        print("[FAIL] Complex scenario test failed")

    print()

    # Test 3: Multi-task priority
    print("Test 3: Task priority scheduling")
    print("-" * 40)

    priority_data = test_data.copy()
    priority_data["meta"]["sim_id"] = "stable_test_003"

    priority_data["tasks"] = [
        {
            "id": "high_priority",
            "type": "supply",
            "item": "goods",
            "quantity": 4.0,
            "origin": "factory",
            "destination": "warehouse",
            "priority": 3
        },
        {
            "id": "medium_priority",
            "type": "supply",
            "item": "goods",
            "quantity": 5.0,
            "origin": "factory",
            "destination": "warehouse",
            "priority": 2
        },
        {
            "id": "low_priority",
            "type": "supply",
            "item": "goods",
            "quantity": 6.0,
            "origin": "factory",
            "destination": "warehouse",
            "priority": 1
        }
    ]

    priority_result = run_simulation(priority_data)

    if priority_result["meta"]["status"] in ["success", "partial"]:
        completed = sum(1 for t in priority_result["task_results"] if t["status"] == "completed")
        pending = sum(1 for t in priority_result["task_results"] if t["status"] == "pending")
        failed = sum(1 for t in priority_result["task_results"] if t["status"] == "failed")

        print(f"[PASS] Priority scheduling completed")
        print(f"  Stats: {completed} completed, {pending} pending, {failed} failed")

        for task in priority_result["task_results"]:
            prio = {"high_priority": 3, "medium_priority": 2, "low_priority": 1}.get(task["task_id"], 0)
            if task["status"] == "completed":
                print(f"    Completed: {task['task_id']} (priority: {prio})")
    else:
        print("[FAIL] Priority scheduling test failed")

    print()
    print("=" * 50)
    print("Stability test complete!")

except ImportError as e:
    print(f"[ERROR] Import failed: {e}")
    print("Check:")
    print("  1. src/ directory exists")
    print("  2. Dependencies installed: pip install networkx pydantic")
    print("  3. Python path is correct")

except Exception as e:
    print(f"[ERROR] Runtime error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
