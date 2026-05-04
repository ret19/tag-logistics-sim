import json
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

# 测试基本数据结构
print("=== 测试基本数据结构 ===")

# 测试InputData模型
try:
    from models.data_models import InputData, Network, Node, Edge, FleetTemplate, Task, GlobalModifiers
    
    # 创建示例网络
    network = Network(
        nodes=[
            Node(id="A", name="基地", type="hub", capacity=1000),
            Node(id="B", name="前哨", type="outpost", capacity=500),
        ],
        edges=[
            Edge(
                id="AB",
                from_node="A",
                to_node="B",
                distance=100,
                condition=0.8,
                danger_level=0.1,
                blocked=False,
                one_way=False
            )
        ]
    )
    
    print("✓ 网络模型创建成功")
    
    # 创建运力模板
    fleet_templates = {
        "truck": FleetTemplate(
            speed=60,
            capacity=5,
            fuel_consume=0.3,
            tags=["运输"]
        )
    }
    
    print("✓ 运力模板创建成功")
    
    # 创建输入数据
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
    
    print("✓ 输入数据模型创建成功")
    print(f"仿真ID: {input_data.meta.sim_id}")
    print(f"节点数量: {len(input_data.network.nodes)}")
    print(f"边数量: {len(input_data.network.edges)}")
    print(f"任务数量: {len(input_data.tasks)}")
    
except Exception as e:
    print(f"✗ 数据结构测试失败: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n=== 测试完成 ===")
