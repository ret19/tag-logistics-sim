from typing import List, Tuple, Dict
from ..models.data_models import Edge, FleetTemplate, GlobalModifiers


class AttritionCalculator:
    """损耗计算器"""
    
    @staticmethod
    def calculate_edge_loss_rate(
        edge: Edge,
        modifiers: GlobalModifiers
    ) -> float:
        """计算单边损耗率（每百公里）

        根据规范文档§4.3.1公式:
        loss_rate_per_100km = attrition_base * (1 + danger_level) * (1 - condition * weight)
        可通过 global_modifiers 配置上限和权重
        """
        base_rate = modifiers.attrition_base
        condition_weight = getattr(modifiers, 'attrition_condition_weight', 0.5)
        loss_limit = getattr(modifiers, 'attrition_limit', 0.3)

        danger_factor = 1.0 + edge.danger_level
        condition_factor = 1.0 - edge.condition * condition_weight

        loss_rate = base_rate * danger_factor * condition_factor
        return min(loss_rate, loss_limit)
    
    @staticmethod
    def calculate_total_loss(
        sent_quantity: float,
        route_edges: List[Edge],
        total_distance: float,
        modifiers: GlobalModifiers
    ) -> Tuple[float, float, Dict[str, float]]:
        """计算总损耗
        
        参数:
            sent_quantity: 发送数量
            route_edges: 路径上的边列表
            total_distance: 总距离(km)
            modifiers: 全局修正因子
            
        返回: (到达数量, 损耗数量, 损耗详情)
        """
        if not route_edges or total_distance <= 0:
            return sent_quantity, 0.0, {}
        
        total_loss_ratio = 0.0
        loss_details = {
            "attrition": 0.0,
            "cause": []
        }
        
        # 计算每条边的损耗
        for edge in route_edges:
            loss_rate_per_100km = AttritionCalculator.calculate_edge_loss_rate(edge, modifiers)
            edge_loss_ratio = loss_rate_per_100km * (edge.distance / 100.0)
            total_loss_ratio += edge_loss_ratio
        
        # 限制总损耗比例（防止超过100%）
        total_loss_ratio = min(total_loss_ratio, 0.99)
        
        # 计算损耗数量
        loss_quantity = sent_quantity * total_loss_ratio
        arrived_quantity = sent_quantity - loss_quantity
        
        # 构建损耗原因
        if total_loss_ratio > 0:
            loss_details["cause"].append("road_condition")
            if any(e.danger_level > 0.5 for e in route_edges):
                loss_details["cause"].append("danger")
        
        loss_details["attrition"] = loss_quantity
        
        return arrived_quantity, loss_quantity, loss_details
    
    @staticmethod
    def calculate_travel_time(
        total_distance: float,
        fleet_template: FleetTemplate,
        weather_factor: float = 1.0
    ) -> float:
        """计算行驶时间
        
        根据规范文档§4.3.2公式:
        travel_time = distance_km / (fleet_template.speed * weather_factor)
        """
        effective_speed = fleet_template.speed * weather_factor
        if effective_speed <= 0:
            return float("inf")
        
        return total_distance / effective_speed
    
    @staticmethod
    def calculate_fuel_consumption(
        total_distance: float,
        fleet_template: FleetTemplate
    ) -> float:
        """计算燃料消耗
        
        公式: consumed = distance * fleet_template.fuel_consume
        """
        return total_distance * fleet_template.fuel_consume
    
    @staticmethod
    def calculate_total_task_time(
        travel_time: float,
        loading_time: float = 1.0,
        unloading_time: float = 1.0
    ) -> float:
        """计算任务总时间
        
        根据规范文档§4.3.2:
        total_time = 装载时间 + 路径行驶时间总和 + 卸载时间
        """
        return loading_time + travel_time + unloading_time
