from typing import List, Tuple, Dict, Optional, Any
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
        """计算总损耗（向后兼容，不使用标签规则）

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
    def calculate_total_loss_with_tags(
        sent_quantity: float,
        route_edges: List[Edge],
        total_distance: float,
        modifiers: GlobalModifiers,
        item_tags: List[str],
        fleet_tags: List[str],
        tag_matcher: Any = None,
        game_state: Optional[Dict] = None
    ) -> Tuple[float, float, Dict[str, float]]:
        """计算总损耗（使用标签规则）

        tag_matcher: TagMatcher 实例（有规则时使用；None 则退化到 calculate_total_loss）
        game_state: GameState 数值快照，用于规则中的 game_state 条件
        """
        if not route_edges or total_distance <= 0:
            return sent_quantity, 0.0, {}

        if tag_matcher is None or not tag_matcher.has_rules:
            return AttritionCalculator.calculate_total_loss(
                sent_quantity, route_edges, total_distance, modifiers
            )

        total_loss_ratio = 0.0
        loss_details = {
            "attrition": 0.0,
            "cause": []
        }

        for edge in route_edges:
            edge_tags = getattr(edge, 'tags', [])
            attrition_effects = tag_matcher.evaluate_attrition(
                item_tags, edge_tags, fleet_tags, game_state=game_state
            )
            extra = attrition_effects.get("extra_attrition", 0.0)

            # 基础损耗 + 标签修正
            base_loss = AttritionCalculator.calculate_edge_loss_rate(edge, modifiers)
            adjusted_loss = max(0.0, base_loss + extra)
            edge_loss_ratio = adjusted_loss * (edge.distance / 100.0)
            total_loss_ratio += edge_loss_ratio

            # 记录损耗原因
            if attrition_effects.get("can_destroy"):
                loss_details["cause"].append("destroyed")
            elif extra > 0.02:
                loss_details["cause"].append("tag_attrition")

        # 如果标签规则没给出任何原因，回退到旧逻辑
        if not loss_details["cause"] and total_loss_ratio > 0:
            loss_details["cause"].append("road_condition")

        # 限制总损耗比例
        total_loss_ratio = min(total_loss_ratio, 0.99)

        loss_quantity = sent_quantity * total_loss_ratio
        arrived_quantity = sent_quantity - loss_quantity

        loss_details["attrition"] = loss_quantity

        return arrived_quantity, loss_quantity, loss_details
    
    @staticmethod
    def calculate_travel_time(
        total_distance: float,
        fleet_template: FleetTemplate,
        weather_factor: float = 1.0,
        speed_multiplier: float = 1.0
    ) -> float:
        """计算行驶时间

        根据规范文档§4.3.2公式:
        travel_time = distance_km / (fleet_template.speed * weather_factor * speed_multiplier)
        """
        effective_speed = fleet_template.speed * weather_factor * speed_multiplier
        if effective_speed <= 0:
            return float("inf")

        return total_distance / effective_speed

    @staticmethod
    def calculate_travel_time_with_tags(
        route_edges: List[Edge],
        fleet_template: FleetTemplate,
        weather_factor: float = 1.0,
        fleet_tags: Optional[List[str]] = None,
        item_tags: Optional[List[str]] = None,
        tag_matcher: Any = None,
        game_state: Optional[Dict] = None
    ) -> float:
        """计算行驶时间（使用标签规则，逐边计算）

        travel_time = sum(edge.distance / (speed * weather * edge_speed_multiplier))
        game_state: GameState 数值快照，用于规则中的 game_state 条件
        """
        if fleet_tags is None:
            fleet_tags = []
        if item_tags is None:
            item_tags = []

        if tag_matcher is None or not tag_matcher.has_rules:
            total_dist = sum(e.distance for e in route_edges)
            return AttritionCalculator.calculate_travel_time(
                total_dist, fleet_template, weather_factor
            )

        total_time = 0.0
        for edge in route_edges:
            edge_tags = getattr(edge, 'tags', [])
            edge_effects = tag_matcher.evaluate_edge(
                edge_tags, fleet_tags, item_tags, game_state=game_state
            )
            move_effects = tag_matcher.evaluate_movement(
                edge_tags, fleet_tags, [], game_state=game_state
            )
            sm = edge_effects.get("speed_multiplier", 1.0) * move_effects.get("speed_multiplier", 1.0)
            if sm <= 0:
                return float("inf")
            effective_speed = fleet_template.speed * weather_factor * sm
            total_time += edge.distance / effective_speed

        return total_time
    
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
