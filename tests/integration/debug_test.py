"""
Debug the simulation step by step
"""

import sys
import os

# Add src directory to Python path
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_dir)

print("Debugging FOB Simulation")
print("=" * 50)

try:
    # Test each component separately
    
    print("1. Testing data models...")
    from models.data_models import Node, Edge, Network, FleetTemplate, Task
    
    # Create network
    network = Network(
        nodes=[
            Node(id="base", name="Base", type="hub", capacity=5000),
            Node(id="outpost", name="Outpost", type="outpost", capacity=1000)
        ],
        edges=[
            Edge(
                id="road_1",
                from_node="base",
                to_node="outpost",
                distance=120,
                condition=0.8,
                danger_level=0.1,
                blocked=False,
                one_way=False
            )
        ]
    )
    print("   Network created successfully")
    
    print("\n2. Testing fleet templates...")
    truck_template = FleetTemplate(
        speed=60,
        capacity=5,
        fuel_consume=0.3,
        tags=["运输"]  # Chinese tag
    )
    print(f"   Truck tags: {truck_template.tags}")
    print(f"   Has '运输' tag: {'运输' in truck_template.tags}")
    
    print("\n3. Testing task creation...")
    task = Task(
        id="test_task",
        type="supply",
        item="ammo",
        quantity=200,
        origin="base",
        destination="outpost",
        priority=1
    )
    print(f"   Task created: {task.id}")
    print(f"   Quantity: {task.quantity}")
    print(f"   Origin: {task.origin} -> Destination: {task.destination}")
    
    print("\n4. Testing fleet manager...")
    from models.fleet_manager import FleetManager, FleetInstance
    
    fleet_manager = FleetManager()
    print(f"   Fleet manager initialized")
    
    # Test fleet ID generation
    fleet_id = fleet_manager.generate_fleet_id("truck")
    print(f"   Generated fleet ID: {fleet_id}")
    
    print("\n5. Testing path planner...")
    from algorithms.path_planner import PathPlanner
    
    planner = PathPlanner(network)
    path, distance = planner.find_shortest_path("base", "outpost")
    print(f"   Path found: {path}")
    print(f"   Distance: {distance}")
    
    print("\n6. Testing attrition calculator...")
    from algorithms.attrition_calculator import AttritionCalculator
    
    # Create edge and modifiers
    edge = network.edges[0]
    
    class MockModifiers:
        attrition_base = 0.02
        weather_factor = 1.0
    
    modifiers = MockModifiers()
    loss_rate = AttritionCalculator.calculate_edge_loss_rate(edge, modifiers)
    print(f"   Loss rate per 100km: {loss_rate*100:.2f}%")
    
    travel_time = AttritionCalculator.calculate_travel_time(
        distance, truck_template, modifiers.weather_factor
    )
    print(f"   Travel time: {travel_time:.2f} hours")
    
    print("\n" + "=" * 50)
    print("All components tested successfully!")
    print("System architecture is working.")
    
except Exception as e:
    print(f"\nError during debugging: {str(e)}")
    import traceback
    traceback.print_exc()
