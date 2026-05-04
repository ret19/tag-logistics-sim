import json
import sys
import os
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core.simulator import run_simulation


def test_simple_scenario():
    """测试简单场景"""
    print("=== 测试简单场景 ===")
    
    # 加载测试数据
    test_file = Path(__file__).parent.parent / "examples" / "test_simple.json"
    with open(test_file, "r", encoding="utf-8") as f:
        input_data = json.load(f)
    
    # 运行仿真
    result = run_simulation(input_data)
    
    # 验证结果
    assert result["meta"]["status"] in ["success", "partial"], "仿真状态异常"
    assert len(result["task_results"]) == 1, "应该有1个任务结果"
    
    task_result = result["task_results"][0]
    assert task_result["status"] == "completed", "任务应该完成"
    assert task_result["arrived_quantity"] > 0, "应该有物资到达"
    assert task_result["time_taken"] > 0, "应该有时间消耗"
    assert task_result["route"], "应该有路径"
    assert task_result["fleet_instance_used"], "应该使用了运力"
    
    # 检查库存更新
    updated_inv = result["updated_inventory"]
    assert "node_A" in updated_inv, "node_A库存应该更新"
    assert "node_C" in updated_inv, "node_C库存应该更新"
    
    print(f"✓ 任务完成: {task_result['task_id']}")
    print(f"  到达数量: {task_result['arrived_quantity']}")
    print(f"  耗时: {task_result['time_taken']:.2f}小时")
    print(f"  路径: {' -> '.join(task_result['route'])}")
    print()


def test_competition_scenario():
    """测试竞争场景"""
    print("=== 测试竞争场景 ===")
    
    # 加载测试数据
    test_file = Path(__file__).parent.parent / "examples" / "test_competition.json"
    with open(test_file, "r", encoding="utf-8") as f:
        input_data = json.load(f)
    
    # 运行仿真
    result = run_simulation(input_data)
    
    # 验证结果
    assert result["meta"]["status"] in ["success", "partial"], "仿真状态异常"
    assert len(result["task_results"]) == 3, "应该有3个任务结果"
    
    # 统计任务状态
    completed = sum(1 for tr in result["task_results"] if tr["status"] == "completed")
    pending = sum(1 for tr in result["task_results"] if tr["status"] == "pending")
    failed = sum(1 for tr in result["task_results"] if tr["status"] == "failed")
    
    print(f"任务完成情况: 完成={completed}, 等待中={pending}, 失败={failed}")
    
    # 检查高优先级任务是否完成
    high_priority_task = next(tr for tr in result["task_results"] if tr["task_id"] == "task_high_priority")
    assert high_priority_task["status"] == "completed", "高优先级任务应该完成"
    
    print(f"✓ 高优先级任务完成")
    print(f"  {len(result.get('pending_tasks', []))} 个任务进入等待状态")
    print()


def run_tests():
    """运行所有测试"""
    print("开始运行FOB物流仿真测试...")
    print()
    
    try:
        test_simple_scenario()
        test_competition_scenario()
        
        print("=" * 50)
        print("测试完成！✓")
        
    except Exception as e:
        print(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(run_tests())