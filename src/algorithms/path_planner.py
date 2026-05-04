from typing import List, Tuple, Optional, Dict
import networkx as nx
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
            G.add_node(node.id)
        
        # 添加边
        for edge in self.network.edges:
            if edge.blocked:
                continue  # 跳过阻断的边
            
            weight = self._calculate_edge_weight(edge)
            
            G.add_edge(edge.from_node, edge.to_node, 
                      weight=weight, 
                      distance=edge.distance,
                      condition=edge.condition,
                      danger_level=edge.danger_level,
                      edge_id=edge.id)
            
            # 如果是双向边且不是单向的，添加反向边
            if not edge.one_way:
                G.add_edge(edge.to_node, edge.from_node,
                          weight=weight,
                          distance=edge.distance,
                          condition=edge.condition,
                          danger_level=edge.danger_level,
                          edge_id=edge.id)
        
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
        """寻找最短路径
        
        返回: (路径节点序列, 总折算距离)
        
        注意: 这里使用的是折算后的权重距离，不是实际距离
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
