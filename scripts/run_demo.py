"""
FOB物流仿真系统演示
"""

import json
import sys
import os

# 设置Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, "src")
sys.path.insert(0, src_dir)

print("FOB物流仿真系统演示")
print("=" * 60)

# 直接使用相对导入
try:
    # 导入需要的模块
    import algorithms.path_planner as path_planner_module
    import algorithms.attrition_calculator as attrition_module
    import models.data_models as data_models
    import models.fleet_manager as fleet_manager_module
    import core.inventory_manager as inventory_module
    
    print("✓ 模块导入成功")
    
    # 创建测试数据
    print("\n1. 创建测试网络...")
    
    # 创建网络
    network = data_models.Network(
        nodes=[
            data_models.Node(id="base", name="主基地", type="hub", capacity=5000),
            data_models.Node(id="outpost", name="前哨站", type="outpost", capacity=1000),
        ],
        edges=[
            data_models.Edge(
                id="road_1",
                from_node="base",
                to_node="outpost",
                distance=100,
                condition=0.8,
                danger_level=0.1,
                blocked=False,
                one_way=False
            )
        ]
    )
    
    print(f"  节点: {[node.id for node in network.nodes]}")
    print(f"  边: {[edge.id for edge in network.edges]}")
    
    # 创建运力模板
    print("\n2. 创建运力模板...")
    truck_template = data_models.FleetTemplate(
        speed=60,
        capacity=5,
        fuel_consume=0.3,
        tags=["运输"]
    )
    
    print(f"  卡车: 速度{truck_template.speed}km/h, 容量{truck_template.capacity}吨")
    
    # 创建任务
    print("\n3. 创建运输任务...")
    task = data_models.Task(
        id="supply_mission",
        type="supply",
        item="弹药",
        quantity=3,
        origin="base",
        destination="outpost",
        priority=1
    )
    
    print(f"  任务: 从{task.origin}运输{task.quantity}吨{task.item}到{task.destination}")
    
    # 测试路径规划
    print("\n4. 测试路径规划...")
    planner = path_planner_module.PathPlanner(network)
    path, distance = planner.find_shortest_path("base", "outpost")
    
    if path:
        print(f"  最短路径: {' -> '.join(path)}")
        print(f"  距离: {distance:.1f}公里")
    else:
        print("  无法找到路径")
    
    # 测试损耗计算
    print("\n5. 测试损耗计算...")
    edge = network.edges[0]
    modifiers = data_models.GlobalModifiers()
    
    loss_rate = attrition_module.AttritionCalculator.calculate_edge_loss_rate(edge, modifiers)
    print(f"  单边损耗率: {loss_rate*100:.1f}% 每百公里")
    
    travel_time = attrition_module.AttritionCalculator.calculate_travel_time(
        distance, truck_template, modifiers.weather_factor
    )
    print(f"  行驶时间: {travel_time:.2f}小时")
    
    # 测试总时间计算
    total_time = attrition_module.AttritionCalculator.calculate_total_task_time(travel_time)
    print(f"  总任务时间: {total_time:.2f}小时")
    
    print("\n" + "=" * 60)
    print("演示完成！系统核心功能正常工作。")
    
except ImportError as e:
    print(f"导入错误: {str(e)}")
    print("请确保所有依赖已安装: pip install networkx numpy pydantic")
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()
