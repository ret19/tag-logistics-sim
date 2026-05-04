"""
网络可视化组件 (GDScript)
在Godot中渲染物流网络拓扑
"""
extends Control
class_name LogisticsNetworkView

# 导出变量
@export var node_radius: float = 20.0
@export var node_color: Color = Color.SKY_BLUE
@export var edge_color: Color = Color.WHITE
@export var edge_width: float = 2.0
@export var path_color: Color = Color.GREEN
@export var path_width: float = 4.0
@export var selected_color: Color = Color.YELLOW
@export var blocked_color: Color = Color.RED
@export var one_way_arrow_length: float = 15.0

# 内部变量
var _nodes: Dictionary = {}  # node_id -> {position: Vector2, data: Dictionary}
var _edges: Array = []       # [{from: node_id, to: node_id, data: Dictionary}]
var _paths: Array = []       # [[node_id1, node_id2, ...]]
var _selected_nodes: Array = []
var _node_positions: Dictionary = {}  # node_id -> Vector2


func _ready():
    """初始化"""
    pass


func update_network(simulation_result: Dictionary):
    """
    更新网络显示

    Args:
        simulation_result: 仿真结果数据
    """
    clear()

    # 1. 解析网络数据
    var network = simulation_result.get("network", {})
    if not network:
        print("警告: 仿真结果中没有网络数据")
        return

    # 2. 创建节点
    var nodes_data = network.get("nodes", [])
    for node_data in nodes_data:
        add_node(node_data)

    # 3. 创建边
    var edges_data = network.get("edges", [])
    for edge_data in edges_data:
        add_edge(edge_data)

    # 4. 高亮任务路径
    highlight_task_paths(simulation_result)

    # 5. 请求重绘
    queue_redraw()


func add_node(node_data: Dictionary):
    """添加节点"""
    var node_id = node_data.get("id", "")
    if node_id.is_empty():
        return

    # 生成随机位置（如果还没有）
    if not _node_positions.has(node_id):
        var viewport_size = get_size()
        var margin = Vector2(50, 50)
        var random_pos = Vector2(
            margin.x + randf() * (viewport_size.x - 2 * margin.x),
            margin.y + randf() * (viewport_size.y - 2 * margin.y)
        )
        _node_positions[node_id] = random_pos

    # 存储节点数据
    _nodes[node_id] = {
        "position": _node_positions[node_id],
        "data": node_data
    }


func add_edge(edge_data: Dictionary):
    """添加边"""
    var from_node = edge_data.get("from", "")
    var to_node = edge_data.get("to", "")

    if from_node.is_empty() or to_node.is_empty():
        return

    # 确保节点存在
    if not _nodes.has(from_node):
        print("警告: 边起点节点不存在:", from_node)
        return
    if not _nodes.has(to_node):
        print("警告: 边终点节点不存在:", to_node)
        return

    _edges.append({
        "from": from_node,
        "to": to_node,
        "data": edge_data
    })


func highlight_task_paths(simulation_result: Dictionary):
    """高亮任务路径"""
    var task_results = simulation_result.get("task_results", [])

    for task_result in task_results:
        var status = task_result.get("status", "")
        var route = task_result.get("route", [])

        if status == "completed" and route.size() >= 2:
            # 只高亮成功的任务路径
            _paths.append(route)


func clear():
    """清除所有图形元素"""
    _nodes.clear()
    _edges.clear()
    _paths.clear()
    _selected_nodes.clear()
    queue_redraw()


func select_node(node_id: String):
    """选择节点"""
    if _nodes.has(node_id):
        if not _selected_nodes.has(node_id):
            _selected_nodes.append(node_id)
        queue_redraw()


func deselect_node(node_id: String):
    """取消选择节点"""
    _selected_nodes.erase(node_id)
    queue_redraw()


func clear_selection():
    """清除所有选择"""
    _selected_nodes.clear()
    queue_redraw()


func _draw():
    """绘制图形"""
    # 1. 绘制边
    _draw_edges()

    # 2. 绘制路径
    _draw_paths()

    # 3. 绘制节点
    _draw_nodes()

    # 4. 绘制节点标签
    _draw_node_labels()

    # 5. 绘制边标签
    _draw_edge_labels()


func _draw_edges():
    """绘制边"""
    for edge in _edges:
        var from_node = _nodes.get(edge.from, {})
        var to_node = _nodes.get(edge.to, {})
        var edge_data = edge.get("data", {})

        if from_node.is_empty() or to_node.is_empty():
            continue

        var from_pos = from_node.get("position", Vector2.ZERO)
        var to_pos = to_node.get("position", Vector2.ZERO)

        # 计算边的实际位置（考虑节点半径）
        var direction = (to_pos - from_pos).normalized()
        var actual_from_pos = from_pos + direction * node_radius
        var actual_to_pos = to_pos - direction * node_radius

        # 根据边属性选择颜色
        var color = edge_color
        if edge_data.get("blocked", false):
            color = blocked_color
        elif edge_data.get("danger_level", 0) > 0.5:
            color = Color.ORANGE_RED

        # 绘制边
        draw_line(actual_from_pos, actual_to_pos, color, edge_width)

        # 绘制单向箭头（如果是单向边）
        if edge_data.get("one_way", false):
            _draw_arrow(actual_from_pos, actual_to_pos, color, edge_width)


func _draw_arrow(from_pos: Vector2, to_pos: Vector2, color: Color, width: float):
    """绘制箭头"""
    var direction = (to_pos - from_pos).normalized()
    var arrow_tip = to_pos

    # 箭头两翼
    var perpendicular = Vector2(direction.y, -direction.x)
    var left_wing = arrow_tip - direction * one_way_arrow_length + perpendicular * one_way_arrow_length * 0.5
    var right_wing = arrow_tip - direction * one_way_arrow_length - perpendicular * one_way_arrow_length * 0.5

    # 绘制箭头
    draw_line(arrow_tip, left_wing, color, width)
    draw_line(arrow_tip, right_wing, color, width)


func _draw_paths():
    """绘制任务路径"""
    for path in _paths:
        if path.size() < 2:
            continue

        for i in range(path.size() - 1):
            var from_node_id = path[i]
            var to_node_id = path[i + 1]

            var from_node = _nodes.get(from_node_id, {})
            var to_node = _nodes.get(to_node_id, {})

            if from_node.is_empty() or to_node.is_empty():
                continue

            var from_pos = from_node.get("position", Vector2.ZERO)
            var to_pos = to_node.get("position", Vector2.ZERO)

            var direction = (to_pos - from_pos).normalized()
            var actual_from_pos = from_pos + direction * node_radius
            var actual_to_pos = to_pos - direction * node_radius

            draw_line(actual_from_pos, actual_to_pos, path_color, path_width)


func _draw_nodes():
    """绘制节点"""
    for node_id in _nodes:
        var node_info = _nodes[node_id]
        var position = node_info.get("position", Vector2.ZERO)
        var node_data = node_info.get("data", {})

        # 选择颜色
        var color = node_color
        if _selected_nodes.has(node_id):
            color = selected_color

        # 根据节点类型调整颜色
        match node_data.get("type", ""):
            "hub":
                color = Color.ROYAL_BLUE
            "outpost":
                color = Color.FOREST_GREEN
            "village":
                color = Color.SANDY_BROWN

        # 绘制节点
        draw_circle(position, node_radius, color)

        # 外框
        draw_arc(position, node_radius, 0, TAU, 32, Color.WHITE, 2.0, true)


func _draw_node_labels():
    """绘制节点标签"""
    for node_id in _nodes:
        var node_info = _nodes[node_id]
        var position = node_info.get("position", Vector2.ZERO)
        var node_data = node_info.get("data", {})

        var name = node_data.get("name", node_id)
        var font = get_theme_default_font()
        var font_size = get_theme_default_font_size()

        # 节点名称
        var name_pos = position + Vector2(0, node_radius + 20)
        draw_string(font, name_pos, name, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size)

        # 节点类型
        var type = node_data.get("type", "")
        var type_pos = position + Vector2(0, node_radius + 40)
        draw_string(font, type_pos, type, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size * 0.8)


func _draw_edge_labels():
    """绘制边标签"""
    for edge in _edges:
        var from_node = _nodes.get(edge.from, {})
        var to_node = _nodes.get(edge.to, {})
        var edge_data = edge.get("data", {})

        if from_node.is_empty() or to_node.is_empty():
            continue

        var from_pos = from_node.get("position", Vector2.ZERO)
        var to_pos = to_node.get("position", Vector2.ZERO)

        # 标签位置在边中间
        var label_pos = (from_pos + to_pos) * 0.5
        var font = get_theme_default_font()
        var font_size = get_theme_default_font_size() * 0.7

        # 距离标签
        var distance = edge_data.get("distance", 0)
        var distance_text = "%.1f km" % distance
        var distance_pos = label_pos + Vector2(0, -10)
        draw_string(font, distance_pos, distance_text, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size)

        # 道路状况标签
        var condition = edge_data.get("condition", 0)
        var condition_text = "%.1f" % condition
        var condition_pos = label_pos + Vector2(0, 10)
        draw_string(font, condition_pos, condition_text, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size)


func get_node_at_position(screen_pos: Vector2) -> String:
    """
    获取屏幕位置处的节点ID

    Args:
        screen_pos: 屏幕位置

    Returns:
        节点ID，如果没有节点则返回空字符串
    """
    for node_id in _nodes:
        var node_info = _nodes[node_id]
        var position = node_info.get("position", Vector2.ZERO)

        if position.distance_to(screen_pos) <= node_radius:
            return node_id

    return ""


func get_node_data(node_id: String) -> Dictionary:
    """获取节点数据"""
    return _nodes.get(node_id, {}).get("data", {})


func get_edge_data(from_node_id: String, to_node_id: String) -> Dictionary:
    """获取边数据"""
    for edge in _edges:
        if edge.from == from_node_id and edge.to == to_node_id:
            return edge.get("data", {})
        # 如果是双向边，也检查反向
        elif edge.to == from_node_id and edge.from == to_node_id:
            var edge_data = edge.get("data", {}).duplicate(true)
            # 反转单向标志
            if edge_data.get("one_way", false):
                edge_data["one_way"] = false
            return edge_data

    return {}


func get_selected_nodes() -> Array:
    """获取选中的节点"""
    return _selected_nodes.duplicate()


# 输入处理
func _gui_input(event: InputEvent):
    """处理GUI输入"""
    if event is InputEventMouseButton:
        if event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
            var click_pos = get_local_mouse_position()
            var clicked_node = get_node_at_position(click_pos)

            if clicked_node.is_empty():
                clear_selection()
            else:
                if event.shift_pressed:
                    # Shift+点击：多选
                    if _selected_nodes.has(clicked_node):
                        deselect_node(clicked_node)
                    else:
                        select_node(clicked_node)
                else:
                    # 单个选择
                    clear_selection()
                    select_node(clicked_node)

                # 发送节点选择信号
                emit_signal("node_selected", clicked_node, get_node_data(clicked_node))


# 信号定义
signal node_selected(node_id: String, node_data: Dictionary)
signal edge_clicked(from_node_id: String, to_node_id: String, edge_data: Dictionary)