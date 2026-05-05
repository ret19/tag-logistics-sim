from typing import Dict, List, Optional, Tuple, Any
from ..models.data_models import Task, FleetTemplate, Edge, GlobalModifiers
from ..models.fleet_manager import FleetInstance, FleetManager
from ..models.output_models import TaskResult, LossDetail
from .inventory_manager import InventoryManager
from ..algorithms.path_planner import PathPlanner
from ..algorithms.attrition_calculator import AttritionCalculator
from ..algorithms.tag_matcher import TagMatcher
import copy


class TaskProcessor:
    """任务处理器"""

    def __init__(
        self,
        inventory_manager: InventoryManager,
        fleet_manager: FleetManager,
        path_planner: PathPlanner,
        global_modifiers: GlobalModifiers,
        tag_matcher: Optional[TagMatcher] = None,
        item_tags: Optional[Dict[str, List[str]]] = None
    ):
        self.inventory_manager = inventory_manager
        self.fleet_manager = fleet_manager
        self.path_planner = path_planner
        self.global_modifiers = global_modifiers
        self.tag_matcher = tag_matcher
        self.item_tags = item_tags or {}
    
    def process_task(self, task: Task) -> Tuple[TaskResult, bool]:
        """处理单个任务
        
        按照规范文档§4.2的贪婪策略
        
        返回: (任务结果, 是否成功执行)
        """
        result = TaskResult(
            task_id=task.id,
            status="pending",
            route=[]
        )
        
        # 1. 检查物资可用性
        available, msg = self.inventory_manager.check_supply_availability(task)
        if not available:
            result.status = "failed"
            return result, False
        
        # 2. 根据控制权分层设计确定路径和运力
        route, fleet_instance, validation_msg = self._determine_route_and_fleet(task)
        
        if not route or not fleet_instance:
            result.status = "failed"
            return result, False
        
        # 3. 锁定运力和物资
        if not self._lock_resources(task, fleet_instance):
            result.status = "failed"
            return result, False
        
        # 4. 计算运输参数
        travel_time, arrived_quantity, loss_details = self._calculate_transport_params(
            task, route, fleet_instance
        )
        
        # 5. 执行运输（更新库存和运力状态）
        success = self._execute_transport(
            task, route, fleet_instance, arrived_quantity, travel_time
        )
        
        # 6. 构建结果
        result.status = "completed" if success else "failed"
        result.arrived_quantity = arrived_quantity if success else 0.0
        result.time_taken = travel_time if success else 0.0
        result.route = route
        result.fleet_instance_used = fleet_instance.id
        result.loss_details = loss_details if success else None
        
        if not success and result.status == "failed":
            # 任务失败，退还款物资并重置运力状态
            self.inventory_manager.refund_supply(task.origin, task.item, task.quantity)
            fleet_instance.complete_task()
        
        return result, success
    
    def _determine_route_and_fleet(
        self, 
        task: Task
    ) -> Tuple[Optional[List[str]], Optional[FleetInstance], str]:
        """确定路径和运力（控制权分层设计）
        
        按照规范文档§8的行为模式矩阵
        """
        # 最高优先级：指定具体运力实例
        if task.assigned_specific_fleet_id:
            fleet = self.fleet_manager.get_fleet_by_id(task.assigned_specific_fleet_id)
            if not fleet:
                return None, None, f"指定运力 {task.assigned_specific_fleet_id} 不存在"
            
            if not fleet.can_assign_task(task.type, task.quantity, check_tags=False):
                return None, None, f"指定运力 {task.assigned_specific_fleet_id} 不可用"
            
            # 完全手动模式：必须指定路径
            if task.route_override:
                valid, msg = self.path_planner.validate_manual_route(task.route_override)
                if not valid:
                    return None, None, f"手动路径无效: {msg}"
                return task.route_override, fleet, ""
            else:
                return None, None, "完全手动模式必须指定route_override"
        
        # 半自动模式：指定运力模板
        elif task.assigned_fleet:
            available_fleets = self.fleet_manager.get_available_fleets(
                task.origin,
                template_name=task.assigned_fleet,
                required_capacity=task.quantity,
                task_type=task.type
            )
            
            if not available_fleets:
                return None, None, f"没有可用的 {task.assigned_fleet} 运力"
            
            fleet = available_fleets[0]  # 选择第一个可用的
            
            # 如果手动指定了路径
            if task.route_override:
                valid, msg = self.path_planner.validate_manual_route(task.route_override)
                if not valid:
                    return None, None, f"手动路径无效: {msg}"
                return task.route_override, fleet, ""
            else:
                # 自动寻路（使用标签规则）
                path, distance = self.path_planner.find_shortest_path_with_tags(
                    task.origin, task.destination,
                    fleet_tags=list(fleet.template.tags),
                    item_tags=self.item_tags.get(task.item, []),
                    tag_matcher=self.tag_matcher
                )
                if not path:
                    return None, None, f"无法找到从 {task.origin} 到 {task.destination} 的路径"
                return path, fleet, ""
        
        # 全自动模式
        else:
            # 获取所有可用的运力
            available_fleets = self.fleet_manager.get_available_fleets(
                task.origin,
                required_capacity=task.quantity,
                task_type=task.type
            )
            
            if not available_fleets:
                return None, None, "没有可用的运输运力"
            
            # 选择最优运力（容量最大）
            fleet = available_fleets[0]
            
            # 自动寻路（使用标签规则）
            path, distance = self.path_planner.find_shortest_path_with_tags(
                task.origin, task.destination,
                fleet_tags=list(fleet.template.tags),
                item_tags=self.item_tags.get(task.item, []),
                tag_matcher=self.tag_matcher
            )
            if not path:
                return None, None, f"无法找到从 {task.origin} 到 {task.destination} 的路径"

            return path, fleet, ""
    
    def _lock_resources(self, task: Task, fleet_instance: FleetInstance) -> bool:
        """锁定资源（物资和运力）"""
        # 扣除物资
        success, msg = self.inventory_manager.deduct_supply(task.origin, task.item, task.quantity)
        if not success:
            return False
        
        # 分配运力
        fleet_instance.assign_task(task.id, task.quantity)
        return True
    
    def _calculate_transport_params(
        self,
        task: Task,
        route: List[str],
        fleet_instance: FleetInstance
    ) -> Tuple[float, float, Optional[LossDetail]]:
        """计算运输参数（时间、到达数量、损耗）"""
        # 获取路径上的边信息
        route_edges = self._get_route_edges(route)

        # 计算总距离
        total_distance = 0.0
        for edge in route_edges:
            total_distance += edge.distance

        # 获取标签
        fleet_tags = list(fleet_instance.template.tags)
        item_tags = self.item_tags.get(task.item, [])

        # 计算时间（使用标签规则逐边计算）
        travel_time = AttritionCalculator.calculate_travel_time_with_tags(
            route_edges,
            fleet_instance.template,
            self.global_modifiers.weather_factor,
            fleet_tags=fleet_tags,
            item_tags=item_tags,
            tag_matcher=self.tag_matcher
        )

        loading_time = getattr(self.global_modifiers, 'load_time_hours', 1.0)
        unloading_time = getattr(self.global_modifiers, 'unload_time_hours', 1.0)
        total_time = AttritionCalculator.calculate_total_task_time(
            travel_time, loading_time, unloading_time
        )

        # 计算损耗（使用标签规则）
        arrived_quantity, loss_quantity, loss_details = AttritionCalculator.calculate_total_loss_with_tags(
            task.quantity,
            route_edges,
            total_distance,
            self.global_modifiers,
            item_tags=item_tags,
            fleet_tags=fleet_tags,
            tag_matcher=self.tag_matcher
        )

        # 构建损耗详情对象
        loss_detail = None
        if loss_quantity > 0:
            loss_detail = LossDetail(
                attrition=loss_quantity,
                cause=loss_details.get("cause", [])
            )

        return total_time, arrived_quantity, loss_detail
    
    def _get_route_edges(self, route: List[str]) -> List[Edge]:
        """获取路径上的边信息"""
        edges = []
        
        # 构建边查找表
        edge_map = {}
        for edge in self.path_planner.network.edges:
            key = (edge.from_node, edge.to_node)
            edge_map[key] = edge
            if not edge.one_way:
                key_rev = (edge.to_node, edge.from_node)
                edge_map[key_rev] = edge
        
        for i in range(len(route) - 1):
            u, v = route[i], route[i + 1]
            edge = edge_map.get((u, v))
            if edge:
                edges.append(edge)
            else:
                print(f"[WARN] 路径段 ({u} -> {v}) 缺少边定义，损耗计算将跳过此段")
        
        return edges
    
    def _execute_transport(
        self,
        task: Task,
        route: List[str],
        fleet_instance: FleetInstance,
        arrived_quantity: float,
        travel_time: float
    ) -> bool:
        """执行运输（更新状态）"""
        try:
            # 更新运力位置到目的地
            self.fleet_manager.update_fleet_location(fleet_instance.id, task.destination)
            
            # 添加物资到目的地
            self.inventory_manager.add_supply(task.destination, task.item, arrived_quantity)
            
            # 完成任务
            fleet_instance.complete_task()
            
            return True
        except Exception:
            return False