#!/usr/bin/env python3
"""
Logistics simulation test suite
"""
import json
import sys
import os
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.simulator import run_simulation


def test_simple_scenario():
    """Test a simple scenario"""
    print("=== Test: Simple Scenario ===")

    # Load test data
    test_file = Path(__file__).parent.parent / "examples" / "test_simple.json"
    with open(test_file, "r", encoding="utf-8") as f:
        input_data = json.load(f)

    # Run simulation
    result = run_simulation(input_data)

    # Verify results
    assert result["meta"]["status"] in ["success", "partial"], "Unexpected sim status"
    assert len(result["task_results"]) == 1, "Should have 1 task result"

    task_result = result["task_results"][0]
    assert task_result["status"] == "completed", "Task should complete"
    assert task_result["arrived_quantity"] > 0, "Should have arrived quantity"
    assert task_result["time_taken"] > 0, "Should have time taken"
    assert task_result["route"], "Should have a path"
    assert task_result["fleet_instance_used"], "Should have used a fleet"

    # Check inventory update
    updated_inv = result["updated_inventory"]
    assert "node_A" in updated_inv, "node_A inventory should be updated"
    assert "node_C" in updated_inv, "node_C inventory should be updated"

    print(f"  OK Task completed: {task_result['task_id']}")
    print(f"    Arrived: {task_result['arrived_quantity']}")
    print(f"    Time: {task_result['time_taken']:.2f}h")
    print(f"    Route: {' -> '.join(task_result['route'])}")
    print()


def test_competition_scenario():
    """Test a competition scenario"""
    print("=== Test: Competition Scenario ===")

    # Load test data
    test_file = Path(__file__).parent.parent / "examples" / "test_competition.json"
    with open(test_file, "r", encoding="utf-8") as f:
        input_data = json.load(f)

    # Run simulation
    result = run_simulation(input_data)

    # Verify results
    assert result["meta"]["status"] in ["success", "partial"], "Unexpected sim status"
    assert len(result["task_results"]) == 3, "Should have 3 task results"

    # Count task statuses
    completed = sum(1 for tr in result["task_results"] if tr["status"] == "completed")
    pending = sum(1 for tr in result["task_results"] if tr["status"] == "pending")
    failed = sum(1 for tr in result["task_results"] if tr["status"] == "failed")

    print(f"  Task results: completed={completed}, pending={pending}, failed={failed}")

    # Check high priority task completed
    high_priority_task = next(tr for tr in result["task_results"] if tr["task_id"] == "task_high_priority")
    assert high_priority_task["status"] == "completed", "High priority task should complete"

    print(f"  OK High priority task completed")
    print(f"  {len(result.get('pending_tasks', []))} task(s) entered pending state")
    print()


def run_tests():
    """Run all tests"""
    print("Logistics Simulation Test Suite")
    print()

    try:
        test_simple_scenario()
        test_competition_scenario()

        print("=" * 50)
        print("All tests passed!")

    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(run_tests())
