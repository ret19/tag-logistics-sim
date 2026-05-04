"""
Fixed test with correct Chinese tags
"""

import json
import sys
import os

# Add src directory to Python path
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

print("FOB Logistics Simulation - Fixed Test")
print("=" * 50)

try:
    from core.simulator import run_simulation
    
    print("[OK] Modules imported")
    
    # Use CORRECT tags according to specification
    test_data = {
        "meta": {
            "sim_id": "fixed_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "Base", "type": "hub", "capacity": 5000},
                {"id": "outpost", "name": "Outpost", "type": "outpost", "capacity": 1000}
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
                "tags": ["运输"]  # Chinese tag as per spec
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
    
    print("\nRunning simulation with correct tags...")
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
    
    # Check if successful
    if result['meta']['status'] in ['success', 'partial'] and result['task_results'][0]['status'] == 'completed':
        print("\n" + "=" * 50)
        print("TEST PASSED! System is working correctly.")
    else:
        print("\n" + "=" * 50)
        print("TEST FAILED - Issues found")
        
except Exception as e:
    print(f"\nError: {str(e)}")
    import traceback
    traceback.print_exc()
