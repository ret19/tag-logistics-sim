"""
Test basic data structure models
"""
import sys
from pathlib import Path

# Add src/ to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
# Now we can import from src.*

# Test basic data structures
print("=== Test basic data structures ===")

try:
    from src.models.data_models import InputData, Network, Node, Edge, FleetTemplate, Task, GlobalModifiers

    # Create sample network
    network = Network(
        nodes=[
            Node(id="A", name="Base Alpha", capacity=1000, tags=["hub"]),
            Node(id="B", name="Outpost Bravo", capacity=500, tags=["outpost"]),
        ],
        edges=[
            Edge(
                id="AB",
                from_node="A",
                to_node="B",
                distance=100,
                blocked=False,
                one_way=False,
                tags=["highway"]
            )
        ]
    )

    print("OK Network model created")

    # Create fleet templates
    fleet_templates = {
        "truck": FleetTemplate(
            speed=60,
            capacity=5,
            fuel_consume=0.3,
            tags=["transport"]
        )
    }

    print("OK Fleet template created")

    # Create input data
    input_data = InputData(
        meta={"sim_id": "test_001"},
        network=network,
        inventory={
            "A": {
                "supplies": {"ammo": 100},
                "equipment": {"truck": 1}
            }
        },
        fleet_templates=fleet_templates,
        tasks=[
            Task(
                id="task1",
                type="supply",
                item="ammo",
                quantity=50,
                origin="A",
                destination="B",
                priority=1
            )
        ],
        global_modifiers=GlobalModifiers()
    )

    print("OK Input data model created")
    print(f"  Sim ID: {input_data.meta.sim_id}")
    print(f"  Nodes: {len(input_data.network.nodes)}")
    print(f"  Edges: {len(input_data.network.edges)}")
    print(f"  Tasks: {len(input_data.tasks)}")

except Exception as e:
    print(f"FAIL Data structure test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n=== Test complete ===")
