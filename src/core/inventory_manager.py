from typing import Dict, Optional, Any, Tuple
from ..models.data_models import Task
import copy


class InventoryManager:
    """库存管理器"""
    
    def __init__(self, initial_inventory: Dict[str, Dict[str, Dict[str, float]]]):
        self.initial_inventory = copy.deepcopy(initial_inventory)
        self.current_inventory = copy.deepcopy(initial_inventory)
    
    def check_supply_availability(self, task: Task) -> Tuple[bool, str]:
        """检查物资可用性
        
        返回: (是否可用, 错误消息)
        """
        node_inv = self.current_inventory.get(task.origin)
        if not node_inv:
            return False, f"节点 {task.origin} 不存在"
        
        supplies = node_inv.get("supplies", {})
        current_qty = supplies.get(task.item, 0.0)
        
        if current_qty < task.quantity:
            return False, f"节点 {task.origin} 的 {task.item} 不足: {current_qty}/{task.quantity}"
        
        return True, ""
    
    def deduct_supply(self, node_id: str, item: str, quantity: float) -> Tuple[bool, str]:
        """扣除物资

        返回: (是否成功, 错误消息)
        """
        node_inv = self.current_inventory.get(node_id)
        if not node_inv:
            return False, f"节点 {node_id} 不存在"

        supplies = node_inv.get("supplies", {})
        if item not in supplies:
            return False, f"物品 {item} 在节点 {node_id} 不存在"

        if supplies[item] < quantity:
            return False, f"物品 {item} 数量不足: {supplies[item]}/{quantity}"

        supplies[item] -= quantity
        return True, ""
    
    def add_supply(self, node_id: str, item: str, quantity: float) -> bool:
        """添加物资"""
        node_inv = self.current_inventory.get(node_id)
        if not node_inv:
            # 如果节点不存在，创建新的库存条目
            self.current_inventory[node_id] = {"supplies": {}, "equipment": {}}
            node_inv = self.current_inventory[node_id]
        
        if "supplies" not in node_inv:
            node_inv["supplies"] = {}
        
        supplies = node_inv["supplies"]
        if item not in supplies:
            supplies[item] = 0.0
        
        supplies[item] += quantity
        return True
    
    def refund_supply(self, node_id: str, item: str, quantity: float) -> bool:
        """退还款物资（用于任务失败的情况）"""
        return self.add_supply(node_id, item, quantity)
    
    def get_current_inventory(self) -> Dict[str, Dict[str, Dict[str, float]]]:
        """获取当前库存"""
        return copy.deepcopy(self.current_inventory)
    
    def get_node_inventory(self, node_id: str) -> Dict[str, float]:
        """获取指定节点的库存"""
        node_inv = self.current_inventory.get(node_id, {})
        return copy.deepcopy(node_inv.get("supplies", {}))
    
    def reset(self):
        """重置到初始状态"""
        self.current_inventory = copy.deepcopy(self.initial_inventory)
