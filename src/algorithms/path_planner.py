from typing import List, Tuple, Optional, Dict, Callable
import networkx as nx
from networkx.classes.function import restricted_view
from ..models.data_models import Network, Edge


class PathPlanner:
    """路径规划器"""

    def __init__(self, network: Network):
        self.network = network
        self.graph = self._build_graph()

    def _build_graph(self):
        """构建网络图"""
        G = nx.DiGraph() if any(e.one_way for e in self.network.edges) else nx.Graph()

        # 添加节点
        for node in self.network.nodes:
            G.add_node(node.id, tags=getattr(node, 'tags', []))

        # 添加边
        for edge in self.network.edges:
            if edge.blocked:
                continue  # 跳过阻断的边

            weight = self._calculate_edge_weight(edge)
            edge_tags = getattr(edge, 'tags', [])

            G.add_edge(edge.from_node, edge.to_node,
                      weight=weight,
                      distance=edge.distance,
                      condition=edge.condition,
                      danger_level=edge.danger_level,
                      edge_id=edge.id,
                      edge_tags=edge_tags)

            # 如果是双向边且不是单向的，添加反向边
            if not edge.one_way:
                G.add_edge(edge.to_node, edge.from_node,
                          weight=weight,
                          distance=edge.distance,
                          condition=edge.condition,
                          danger_level=edge.danger_level,
                          edge_id=edge.id,
                          edge_tags=edge_tags)

        return G

    def _calculate_edge_weight(self, edge: Edge) -> float:
        """计算边权重

        根据规范文档§4.1: weight = distance / condition
        condition为0时，权重设为无穷大
        """
        if edge.condition <= 0:
            return float("inf")

        return edge.distance / edge.condition

    def find_shortest_path(self, start: str, end: str) -> Tuple[List[str], float]:
        """寻找最短路径（不使用标签规则，向后兼容）

        返回: (路径节点序列, 总实际距离)
        """
        try:
            path = nx.shortest_path(self.graph, start, end, weight="weight")
            # 计算实际距离
            total_distance = 0.0
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                edge_data = self.graph[u][v]
                total_distance += edge_data["distance"]

            return path, total_distance
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return [], float("inf")

    def find_shortest_path_with_tags(
        self, start: str, end: str,
        fleet_tags: List[str],
        item_tags: Optional[List[str]] = None,
        tag_matcher = None,
        game_state: Optional[Dict] = None
    ) -> Tuple[List[str], float]:
        """寻找最短路径（使用标签规则计算边权重）

        fleet_tags: 运力标签
        item_tags: 物资标签
        tag_matcher: TagMatcher 实例（有规则时使用；None 则退化为普通寻路）
        game_state: GameState 数值快照（morale/funds/command_points/day），用于规则条件

        策略：
          1. evaluate_edge() → blocked / speed_multiplier / extra_attrition
          2. evaluate_movement() → can_pass / speed_multiplier / max_concurrent
          3. 两者任一阻止则排除该边；两者 speed_multiplier 叠乘

        返回: (路径节点序列, 总实际距离)
        """
        if item_tags is None:
            item_tags = []

        if tag_matcher is None or not tag_matcher.has_rules:
            return self.find_shortest_path(start, end)

        # 1. 识别被标签规则阻断的边 + 计算权重
        blocked_edges = []
        edge_key = "_tag_w"

        for u, v, attrs in self.graph.edges(data=True):
            edge_tags = attrs.get("edge_tags", [])

            # edge_modifiers
            edge_effects = tag_matcher.evaluate_edge(
                edge_tags, fleet_tags, item_tags, game_state=game_state
            )
            # movement_rules（can_pass + speed_multiplier）
            move_effects = tag_matcher.evaluate_movement(
                edge_tags, fleet_tags, [], game_state=game_state
            )

            blocked = edge_effects["blocked"] or not move_effects["can_pass"]
            if blocked:
                blocked_edges.append((u, v))
            else:
                # 两套规则的速度修正叠乘
                sm = edge_effects["speed_multiplier"] * move_effects["speed_multiplier"]
                if sm <= 0:
                    blocked_edges.append((u, v))
                else:
                    self.graph[u][v][edge_key] = attrs["distance"] / sm

        # 2. 构建排除阻断边的视图
        if blocked_edges:
            view = restricted_view(self.graph, [], blocked_edges)
        else:
            view = self.graph

        # 3. 寻路
        try:
            path = nx.dijkstra_path(view, start, end, weight=edge_key)
            # 计算实际距离
            total_distance = 0.0
            for i in range(len(path) - 1):
                u, v = path[i], path[i + 1]
                edge_data = self.graph[u][v]
                total_distance += edge_data["distance"]

            # can_land 检查：目的地 depot 能否降落
            dest_tags = self.graph.nodes[end].get("tags", [])
            landing = tag_matcher.evaluate_movement(
                [], fleet_tags, dest_tags, game_state=game_state
            )
            if not landing["can_pass"]:
                return [], float("inf")

            return path, total_distance
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return [], float("inf")
    
    def validate_manual_route(self, route: List[str]) -> Tuple[bool, str]:
        """验证手动指定的路径
        
        按照规范文档§8.3的要求:
        1. 连续性校验
        2. 阻断校验  
        3. 方向校验
        """
        if len(route) < 2:
            return False, "路径至少需要两个节点"
        
        # 构建边查找表
        edge_map = {}
        for edge in self.network.edges:
            key = (edge.from_node, edge.to_node)
            edge_map[key] = edge
            if not edge.one_way:
                key_rev = (edge.to_node, edge.from_node)
                edge_map[key_rev] = edge
        
        for i in range(len(route) - 1):
            u, v = route[i], route[i + 1]
            
            # 检查边是否存在
            edge = edge_map.get((u, v))
            if not edge:
                return False, f"节点 {u} 到 {v} 之间没有通路"
            
            # 检查边是否阻断
            if edge.blocked:
                return False, f"节点 {u} 到 {v} 的道路被阻断"
            
            # 检查方向是否正确
            if edge.from_node != u and edge.one_way:
                return False, f"节点 {u} 到 {v} 的单行道方向错误"
        
        return True, ""
    
    def calculate_route_distance(self, route: List[str]) -> float:
        """计算指定路径的实际距离"""
        if len(route) < 2:
            return 0.0
        
        total_distance = 0.0
        
        # 构建边查找表
        edge_map = {}
        for edge in self.network.edges:
            key = (edge.from_node, edge.to_node)
            edge_map[key] = edge
            if not edge.one_way:
                key_rev = (edge.to_node, edge.from_node)
                edge_map[key_rev] = edge
        
        for i in range(len(route) - 1):
            u, v = route[i], route[i + 1]
            edge = edge_map.get((u, v))
            if edge:
                total_distance += edge.distance
        
        return total_distance
