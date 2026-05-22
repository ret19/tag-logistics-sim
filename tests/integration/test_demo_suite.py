#!/usr/bin/env python3
"""
Logistics Simulation System - Demo Suite
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def demo_1_basic():
    """Demo 1: Basic transport"""
    print_section("Basic Transport Demo")

    from src.core.simulator import run_simulation

    test_data = {
        "meta": {"sim_id": "demo1"},
        "network": {
            "nodes": [
                {"id": "base", "name": "Base", "capacity": 5000, "tags": ["hub"]},
                {"id": "front", "name": "Front", "capacity": 1000, "tags": ["outpost"]}
            ],
            "edges": [{
                "id": "road", "from": "base", "to": "front",
                "distance": 100, "blocked": False, "one_way": False
            }]
        },
        "inventory": {
            "base": {"supplies": {"ammo": 100}, "equipment": {"truck": 2}}
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 8, "fuel_consume": 0.3, "tags": ["transport"]}
        },
        "tasks": [{
            "id": "supply", "type": "supply", "item": "ammo",
            "quantity": 6, "origin": "base", "destination": "front", "priority": 1
        }],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }

    print("Scenario: Base delivers ammo to front line")
    result = run_simulation(test_data)
    task = result['task_results'][0]

    print(f"Result: {task['status']}")
    if task['status'] == 'completed':
        print(f"Arrived: {task['arrived_quantity']:.1f}, Time: {task['time_taken']:.2f}h")
        print(f"Fleet: {task['fleet_instance_used']}")

    return task['status'] == 'completed'


def demo_2_paths():
    """Demo 2: Path selection"""
    print_section("Path Selection Demo")

    from src.core.simulator import run_simulation

    test_data = {
        "meta": {"sim_id": "demo2"},
        "network": {
            "nodes": [
                {"id": "A", "name": "Start", "capacity": 5000, "tags": ["hub"]},
                {"id": "B", "name": "Midpoint", "capacity": 2000, "tags": ["outpost"]},
                {"id": "C", "name": "Destination", "capacity": 1000, "tags": ["village"]}
            ],
            "edges": [
                {"id": "AC", "from": "A", "to": "C", "distance": 120},
                {"id": "AB", "from": "A", "to": "B", "distance": 70},
                {"id": "BC", "from": "B", "to": "C", "distance": 60}
            ]
        },
        "inventory": {
            "A": {"supplies": {"goods": 100}, "equipment": {"truck": 2}}
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 8, "fuel_consume": 0.3, "tags": ["transport"]}
        },
        "tasks": [{
            "id": "transport", "type": "supply", "item": "goods",
            "quantity": 5, "origin": "A", "destination": "C", "priority": 1
        }],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }

    print("Available paths:")
    print("1. A->C: 120km")
    print("2. A->B->C: 130km")

    result = run_simulation(test_data)
    task = result['task_results'][0]

    if task['status'] == 'completed':
        print(f"System chose: {' -> '.join(task['route'])}")

    return task['status'] == 'completed'


def demo_3_priority():
    """Demo 3: Priority scheduling"""
    print_section("Priority Scheduling Demo")

    from src.core.simulator import run_simulation

    test_data = {
        "meta": {"sim_id": "demo3"},
        "network": {
            "nodes": [
                {"id": "HQ", "name": "HQ", "capacity": 10000, "tags": ["hub"]},
                {"id": "F1", "name": "Front 1", "capacity": 2000, "tags": ["outpost"]},
                {"id": "F2", "name": "Front 2", "capacity": 2000, "tags": ["outpost"]}
            ],
            "edges": [
                {"id": "road1", "from": "HQ", "to": "F1", "distance": 80},
                {"id": "road2", "from": "HQ", "to": "F2", "distance": 100}
            ]
        },
        "inventory": {
            "HQ": {
                "supplies": {"ammo": 200, "medical": 50, "fuel": 300},
                "equipment": {"truck": 2}
            }
        },
        "fleet_templates": {
            "truck": {"speed": 60, "capacity": 10, "fuel_consume": 0.4, "tags": ["transport"]}
        },
        "tasks": [
            {"id": "medical", "type": "supply", "item": "medical", "quantity": 8, "origin": "HQ", "destination": "F1", "priority": 3},
            {"id": "ammo", "type": "supply", "item": "ammo", "quantity": 12, "origin": "HQ", "destination": "F2", "priority": 2},
            {"id": "fuel", "type": "supply", "item": "fuel", "quantity": 15, "origin": "HQ", "destination": "F1", "priority": 1}
        ],
        "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
    }

    print("Task competition with limited fleet:")
    print("Available: 2 trucks, Demand: 3 tasks")
    print("Priority: medical(3) > ammo(2) > fuel(1)")

    result = run_simulation(test_data)

    completed = sum(1 for t in result['task_results'] if t['status'] == 'completed')
    print(f"\nResult: {completed}/3 tasks completed")

    for task in result['task_results']:
        status = 'OK' if task['status'] == 'completed' else task['status']
        print(f"  [{status}] {task['task_id']}: {task['status']}")

    return completed > 0


def main():
    print("="*60)
    print("  Logistics Simulation System - Demo Suite")
    print("="*60)

    try:
        import networkx, pydantic
        print("[OK] Environment check passed")
    except ImportError as e:
        print(f"[FAIL] Environment error: {e}")
        print("Run: pip install networkx pydantic")
        return

    demos = [
        ("Basic Transport", demo_1_basic),
        ("Path Selection", demo_2_paths),
        ("Priority Scheduling", demo_3_priority)
    ]

    results = []
    for name, func in demos:
        try:
            results.append((name, func()))
        except Exception as e:
            print(f"[FAIL] {name} failed: {e!s:.50}")
            results.append((name, False))

    print(f"\n{'='*60}")
    print("Summary:")
    success = sum(1 for _, result in results if result)
    print(f"Passed: {success}/{len(results)} demos")

    if success == len(results):
        print("\nAll demos passed!")
    else:
        print("\nSome demos failed")


if __name__ == "__main__":
    main()
