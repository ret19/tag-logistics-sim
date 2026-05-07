from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, field
from .data_models import FleetTemplate


class FleetState(Enum):
    """运力状态枚举"""
    IDLE = "idle"      # 空闲
    LOADING = "loading" # 装载中
    MOVING = "moving"  # 运输中
    UNLOADING = "unloading" # 卸载中
    ASSIGNED = "assigned" # 已分配但未开始


@dataclass
class FleetInstance:
    """运力实例"""
    id: str  # 格式: {模板名}_{全局序号}
    template_name: str
    template: FleetTemplate
    location: str  # 当前所在节点ID
    state: FleetState = FleetState.IDLE
    assigned_task_id: Optional[str] = None
    current_load: float = 0.0  # 当前载重
    fuel_remaining: float = 100.0  # 剩余燃料百分比
    eta: float = 0.0  # 预计到达时间
    
    def can_assign_task(self, task_type: str, required_capacity: float, check_tags: bool = True) -> bool:
        """检查是否可以分配任务

        check_tags=False 时跳过"运输"标签检查，用于完全手动模式
        """
        if self.state != FleetState.IDLE:
            return False

        if check_tags and _TRANSPORT_TAG not in self.template.tags:
            return False

        if self.template.capacity < required_capacity:
            return False

        return True
    
    def assign_task(self, task_id: str, load: float):
        """分配任务给该运力"""
        self.assigned_task_id = task_id
        self.state = FleetState.ASSIGNED
        self.current_load = load
    
    def start_loading(self, task_id: str, duration: float = 1.0):
        """开始装载"""
        self.assigned_task_id = task_id
        self.state = FleetState.LOADING
        self.eta = duration
    
    def start_moving(self, eta: float):
        """开始移动"""
        self.state = FleetState.MOVING
        self.eta = eta
    
    def complete_task(self):
        """完成任务"""
        self.assigned_task_id = None
        self.state = FleetState.IDLE
        self.current_load = 0.0
        self.eta = 0.0


_TRANSPORT_TAG = "transport"  # 宪法规定的运输能力标签


class FleetManager:
    """运力管理器"""

    def __init__(self):
        self.instances: Dict[str, FleetInstance] = {}
        self._global_counter: int = 0
        self._edge_usage: Dict[str, int] = {}  # edge_id → 当前并发数

    # ==================== 边并发追踪 ====================

    def can_use_edge(self, edge_id: str, max_concurrent: int) -> bool:
        """检查边是否还有并发余量。max_concurrent=0 表示无限制。"""
        if max_concurrent <= 0:
            return True
        return self._edge_usage.get(edge_id, 0) < max_concurrent

    def reserve_edges(self, edge_ids: List[str]):
        """预留边容量"""
        for eid in edge_ids:
            self._edge_usage[eid] = self._edge_usage.get(eid, 0) + 1

    def release_edges(self, edge_ids: List[str]):
        """释放边容量"""
        for eid in edge_ids:
            if eid in self._edge_usage:
                self._edge_usage[eid] = max(0, self._edge_usage[eid] - 1)
    
    def generate_fleet_id(self, template_name: str) -> str:
        """生成运力ID，遵循确定性规则"""
        self._global_counter += 1
        return f"{template_name}_{self._global_counter}"
    
    def initialize_from_inventory(
        self, 
        inventory: Dict[str, Dict[str, Dict[str, float]]],
        fleet_templates: Dict[str, FleetTemplate]
    ) -> Dict[str, List[FleetInstance]]:
        """
        从库存初始化运力实例
        
        按照规范文档§4.2.1的规则:
        1. 遍历 network.nodes 按 id 字母序升序排列
        2. 对每个节点，遍历其 inventory.equipment 中的所有模板（按模板名字母序）
        3. 对每个模板的 count，从 1 开始全局递增分配序号
        """
        self.instances.clear()
        self._global_counter = 0
        
        # 收集所有节点和equipment信息
        node_equipment = {}
        for node_id, node_inv in inventory.items():
            equipment = node_inv.get("equipment", {})
            if equipment:
                node_equipment[node_id] = equipment
        
        # 按节点ID排序
        sorted_nodes = sorted(node_equipment.keys())
        
        # 生成运力实例
        fleet_by_node = {}
        for node_id in sorted_nodes:
            equipment = node_equipment[node_id]
            # 按模板名称排序
            sorted_templates = sorted(equipment.keys())
            
            fleet_by_node[node_id] = []
            for template_name in sorted_templates:
                count = int(equipment[template_name])
                template = fleet_templates.get(template_name)
                if not template:
                    continue
                
                for _ in range(count):
                    fleet_id = self.generate_fleet_id(template_name)
                    instance = FleetInstance(
                        id=fleet_id,
                        template_name=template_name,
                        template=template,
                        location=node_id
                    )
                    self.instances[fleet_id] = instance
                    fleet_by_node[node_id].append(instance)
        
        return fleet_by_node
    
    def initialize_from_fleet_status(
        self,
        fleet_status: Dict[str, Any],
        fleet_templates: Dict[str, FleetTemplate]
    ) -> Dict[str, List[FleetInstance]]:
        """从已有的 fleet_status 初始化运力实例（用于 tick 重算场景）

        fleet_status 格式与 OutputData.fleet_status 一致：
        {fleet_id: {template, location, state, eta, fuel_remaining}}
        """
        self.instances.clear()
        self._global_counter = 0

        fleet_by_node: Dict[str, List[FleetInstance]] = {}

        for fleet_id, status in fleet_status.items():
            template_name = status.get("template", "")
            template = fleet_templates.get(template_name)
            if not template:
                continue

            state_str = status.get("state", "idle")
            try:
                state = FleetState(state_str)
            except ValueError:
                state = FleetState.IDLE

            instance = FleetInstance(
                id=fleet_id,
                template_name=template_name,
                template=template,
                location=status.get("location", ""),
                state=state,
                eta=status.get("eta", 0.0),
                fuel_remaining=status.get("fuel_remaining", 100.0)
            )

            assigned_task = status.get("assigned_task_id")
            if assigned_task:
                instance.assigned_task_id = assigned_task
                instance.current_load = status.get("current_load", 0.0)

            self.instances[fleet_id] = instance

            node = status.get("location", "unknown")
            if node not in fleet_by_node:
                fleet_by_node[node] = []
            fleet_by_node[node].append(instance)

        return fleet_by_node

    def get_available_fleets(
        self,
        location: str,
        template_name: Optional[str] = None,
        required_capacity: float = 0.0,
        task_type: str = "supply"
    ) -> List[FleetInstance]:
        """获取指定位置可用的运力"""
        available = []
        for instance in self.instances.values():
            if instance.location != location:
                continue
            
            if template_name and instance.template_name != template_name:
                continue
            
            if instance.can_assign_task(task_type, required_capacity):
                available.append(instance)
        
        # 按容量大小排序，优先使用大容量运力
        available.sort(key=lambda x: x.template.capacity, reverse=True)
        return available
    
    def get_fleet_by_id(self, fleet_id: str) -> Optional[FleetInstance]:
        """根据ID获取运力实例"""
        return self.instances.get(fleet_id)
    
    def update_fleet_location(self, fleet_id: str, new_location: str):
        """更新运力位置"""
        instance = self.instances.get(fleet_id)
        if instance:
            instance.location = new_location
    
    def reset_counter(self):
        """重置计数器（用于测试）"""
        self._global_counter = 0
