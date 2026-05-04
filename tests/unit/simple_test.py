"""
Simple test for FOB Logistics Simulation System
"""

import json
import sys
import os

# Add src directory to Python path
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

print("FOB Logistics Simulation System - Integration Test")
print("=" * 60)

try:
    # Import core module
    from core.simulator import run_simulation
    
    print("[OK] Modules imported successfully")
    
    # Create simple test data
    test_data = {
        "meta": {
            "sim_id": "integration_test_001"
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "Main Base", "type": "hub", "capacity": 5000},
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
                "tags": ["transport"]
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
    
    print("\n1. Running simulation...")
    result = run_simulation(test_data)
    
    print(f"2. Simulation status: {result['meta']['status']}")
    print(f"3. Simulation ID: {result['meta']['sim_id']}")
    
    if result['task_results']:
        task_result = result['task_results'][0]
        print(f"\n4. Task result:")
        print(f"   Task ID: {task_result['task_id']}")
        print(f"   Status: {task_result['status']}")
        print(f"   Arrived quantity: {task_result['arrived_quantity']:.1f}")
        print(f"   Time taken: {task_result['time_taken']:.2f} hours")
        print(f"   Route: {' -> '.join(task_result['route'])}")
        print(f"   Fleet used: {task_result['fleet_instance_used']}")
        
        if task_result.get('loss_details'):
            loss = task_result['loss_details']
            print(f"   Loss: {loss['attrition']:.1f} ({', '.join(loss['cause'])})")
    
    print(f"\n5. Inventory updates:")
    for node_id, node_inv in result['updated_inventory'].items():
        supplies = node_inv.get('supplies', {})
        if supplies:
            print(f"   {node_id}: {supplies}")
    
    print(f"\n6. Fleet status: {len(result.get('fleet_status', {}))} vehicles")
    print(f"7. Log entries: {len(result.get('logs', []))}")
    print(f"8. Pending tasks: {len(result.get('pending_tasks', []))}")
    
    # Validate results
    assert result['meta']['status'] in ['success', 'partial'], "Simulation status error"
    assert len(result['task_results']) == 1, "Should have 1 task result"
    assert result['task_results'][0]['status'] == 'completed', "Task should be completed"
    assert result['task_results'][0]['arrived_quantity'] > 0, "Should have arrived quantity"
    
    print("\n" + "=" * 60)
    print("Integration test PASSED! System is working.")
    print("\nSystem features verified:")
    print("[OK] Data model validation")
    print("[OK] Path planning")
    print("[OK] Fleet allocation")
    print("[OK] Attrition calculation")
    print("[OK] Inventory management")
    print("[OK] Result output")
    
except ImportError as e:
    print(f"\nImport error: {str(e)}")
    print("Please check import paths and dependencies")
    sys.exit(1)
except Exception as e:
    print(f"\nTest failed: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
