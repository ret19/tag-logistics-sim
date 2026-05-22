import json
from typing import Dict, Any, Optional
import sys
from datetime import datetime

# 绝对导入
from ..models.data_models import InputData
from ..models.fleet_manager import FleetManager
from ..models.output_models import OutputData, TaskResult, FleetStatus, LogEntry
from ..algorithms.path_planner import PathPlanner
from ..algorithms.tag_matcher import TagMatcher
from .inventory_manager import InventoryManager
from .task_processor import TaskProcessor


class SimulationEngine:
    """仿真引擎"""
    
    def __init__(self, input_data: InputData):
        self.input_data = input_data
        self.output_data = OutputData()
        
        # 初始化组件
        self.path_planner = PathPlanner(input_data.network)
        self.inventory_manager = InventoryManager(input_data.inventory)
        self.fleet_manager = FleetManager()
        
        # 初始化运力实例
        if input_data.fleet_status:
            self.fleet_by_node = self.fleet_manager.initialize_from_fleet_status(
                input_data.fleet_status,
                input_data.fleet_templates
            )
        else:
            self.fleet_by_node = self.fleet_manager.initialize_from_inventory(
                input_data.inventory,
                input_data.fleet_templates
            )
        
        # 初始化标签匹配器
        rules_dict = None
        if input_data.rules:
            rules_dict = {
                "edge_modifiers": [r.model_dump(exclude_none=True) for r in input_data.rules.edge_modifiers],
                "attrition_rules": [r.model_dump(exclude_none=True) for r in input_data.rules.attrition_rules],
                "movement_rules": [r.model_dump(exclude_none=True) for r in input_data.rules.movement_rules],
            }
        self.tag_matcher = TagMatcher(rules_dict)

        # 初始化任务处理器
        self.task_processor = TaskProcessor(
            self.inventory_manager,
            self.fleet_manager,
            self.path_planner,
            input_data.global_modifiers,
            self.tag_matcher,
            input_data.item_tags,
            input_data.game_state
        )
        
        # 设置元数据
        self.output_data.meta = {
            "sim_id": input_data.meta.sim_id,
            "timestamp": datetime.now().isoformat(),
            "status": "success"
        }
    
    def run(self) -> OutputData:
        """运行仿真
        
        按照规范文档§4.2的贪婪策略
        """
        # 1. 任务排序：优先级降序，同优先级按ID字母序
        sorted_tasks = sorted(
            self.input_data.tasks,
            key=lambda t: (-t.priority, t.id)
        )
        
        pending_tasks = []
        
        # 2. 处理每个任务
        for task in sorted_tasks:
            try:
                result, success = self.task_processor.process_task(task)
                
                if success:
                    self.output_data.add_task_result(result)
                    self.output_data.add_log("INFO", f"任务 {task.id} 完成")
                else:
                    if result.status == "pending":
                        pending_tasks.append(task.model_dump())
                        self.output_data.add_log("WARN", f"任务 {task.id} 进入pending状态")
                    else:
                        self.output_data.add_log("ERROR", f"任务 {task.id} 失败: {result.status}")
                    
                    self.output_data.add_task_result(result)
            
            except Exception as e:
                # 记录异常但不中断仿真
                self.output_data.add_log("ERROR", f"处理任务 {task.id} 时发生异常: {str(e)}")
                result = TaskResult(
                    task_id=task.id,
                    status="failed",
                    route=[]
                )
                self.output_data.add_task_result(result)
        
        # 3. 构建最终输出
        self._build_final_output(pending_tasks)
        
        # 4. 更新状态
        if pending_tasks:
            self.output_data.meta["status"] = "partial"
        
        return self.output_data
    
    def _build_final_output(self, pending_tasks: list):
        """构建最终输出"""
        # 更新库存
        self.output_data.updated_inventory = self.inventory_manager.get_current_inventory()
        
        # 更新运力状态
        for fleet_id, instance in self.fleet_manager.instances.items():
            fleet_status = FleetStatus(
                template=instance.template_name,
                location=instance.location,
                state=instance.state.value,
                eta=instance.eta,
                fuel_remaining=instance.fuel_remaining
            )
            self.output_data.fleet_status[fleet_id] = fleet_status
        
        # 设置pending任务
        self.output_data.pending_tasks = pending_tasks


def run_simulation(input_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Python模块模式入口函数"""
    try:
        # 解析输入数据
        input_data = InputData(**input_dict)
        
        # 运行仿真
        engine = SimulationEngine(input_data)
        output_data = engine.run()
        
        # 返回字典格式
        return output_data.model_dump()
    
    except Exception as e:
        # 返回错误信息
        return {
            "meta": {
                "sim_id": input_dict.get("meta", {}).get("sim_id", "unknown"),
                "timestamp": datetime.now().isoformat(),
                "status": "failed",
                "error": str(e)
            },
            "task_results": [],
            "updated_inventory": input_dict.get("inventory", {}),
            "fleet_status": {},
            "pending_tasks": [],
            "logs": [{"level": "ERROR", "msg": f"仿真失败: {str(e)}"}]
        }


def main():
    """命令行模式入口函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="FOB物流仿真系统")
    parser.add_argument("--input", required=True, help="输入JSON文件路径")
    parser.add_argument("--output", required=True, help="输出JSON文件路径")
    
    args = parser.parse_args()
    
    try:
        # 读取输入文件
        with open(args.input, "r", encoding="utf-8") as f:
            input_dict = json.load(f)
        
        # 运行仿真
        result = run_simulation(input_dict)
        
        # 写入输出文件
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        # 设置退出码
        if result["meta"]["status"] in ["success", "partial"]:
            sys.exit(0)
        else:
            sys.exit(1)
    
    except FileNotFoundError:
        print(f"错误: 找不到文件 {args.input}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"错误: JSON解析失败 - {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
