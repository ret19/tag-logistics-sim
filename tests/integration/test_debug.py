"""
Debug the simulation components step by step
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

print("Debugging Simulation Components")
print("=" * 50)

try:
    print("\n1. Testing data models...")
    from src.models.data_models import Node, Edge, Network, FleetTemplate, Task

    network = Network(
        nodes=[
            Node(id="base", name="Base", capacity=5000, tags=["hub"]),
            Node(id="outpost", name="Outpost", capacity=1000, tags=["outpost"])
        ],
        edges=[
            Edge(
                id="road_1",
                from_node="base",
                to_node="outpost",
                distance=120,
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
        tags=["transport"]
    )
    print(f"   Truck tags: {truck_template.tags}")
    print(f"   Has 'transport' tag: {'transport' in truck_template.tags}")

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
    from src.models.fleet_manager import FleetManager, FleetInstance

    fleet_manager = FleetManager()
    fleet_id = fleet_manager.generate_fleet_id("truck")
    print(f"   Generated fleet ID: {fleet_id}")

    print("\n5. Testing path planner...")
    from src.algorithms.path_planner import PathPlanner

    planner = PathPlanner(network)
    path, distance = planner.find_shortest_path("base", "outpost")
    print(f"   Path found: {path}")
    print(f"   Distance: {distance}")

    print("\n6. Testing attrition calculator...")
    from src.algorithms.attrition_calculator import AttritionCalculator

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

except Exception as e:
    print(f"\nError during debugging: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
