"""
物流仿真客户端 (GDScript)
用于Godot与物流仿真WEB服务器的通信
"""
extends Node
class_name LogisticsSimulationClient

# 信号定义
## 仿真完成
signal simulation_completed(sim_id: String, result: Dictionary)
## 仿真错误
signal simulation_error(error_message: String)
## 连接状态改变
signal connection_status_changed(is_connected: bool)
## 服务器响应接收
signal server_response_received(status_code: int, response_data: Dictionary)

# 导出变量
@export var server_address: String = "http://127.0.0.1"
@export var server_port: int = 5000
@export var connection_timeout: float = 5.0
@export var auto_connect: bool = true

# 私有变量
var _http_request: HTTPRequest
var _is_connected: bool = false
var _base_url: String

# 缓存的仿真结果
var _cached_results: Dictionary = {}
var _last_request_time: Dictionary = {}


func _ready():
    """节点就绪"""
    # 初始化HTTP请求
    _http_request = HTTPRequest.new()
    add_child(_http_request)
    _http_request.request_completed.connect(_on_request_completed)

    # 基础URL
    _base_url = "%s:%d" % [server_address, server_port]

    # 自动连接
    if auto_connect:
        call_deferred("check_server_connection")


func check_server_connection():
    """检查服务器连接"""
    var url = "%s/api/status" % _base_url

    var error = _http_request.request(url, [], HTTPClient.METHOD_GET)
    if error != OK:
        _update_connection_status(false)
        simulation_error.emit("无法发送连接测试请求")


func _update_connection_status(is_connected: bool):
    """更新连接状态"""
    if _is_connected != is_connected:
        _is_connected = is_connected
        connection_status_changed.emit(_is_connected)

        if _is_connected:
            print("已连接到物流仿真服务器")
        else:
            print("物流仿真服务器连接已断开")


func _on_request_completed(result: int, response_code: int, headers: PackedStringArray, body: PackedByteArray):
    """HTTP请求完成回调"""
    var response_data = {}

    # 解析响应
    if result == HTTPRequest.RESULT_SUCCESS:
        if response_code == 200:
            # 解析JSON响应
            var json_result = JSON.new()
            var parse_error = json_result.parse(body.get_string_from_utf8())

            if parse_error == OK:
                response_data = json_result.get_data()

                # 根据API端点处理响应
                var url = _http_request.get_http_client_status()
                _handle_api_response(url, response_code, response_data)
            else:
                simulation_error.emit("响应JSON解析失败")
        else:
            simulation_error.emit("服务器错误: HTTP %d" % response_code)
    else:
        simulation_error.emit("请求失败: %d" % result)

    # 发射通用响应信号
    server_response_received.emit(response_code, response_data)


func _handle_api_response(url: String, status_code: int, response_data: Dictionary):
    """处理API响应"""
    if url.begins_with("/api/status"):
        # 状态请求
        if status_code == 200:
            _update_connection_status(true)
        else:
            _update_connection_status(false)

    elif url.begins_with("/api/simulate"):
        # 仿真请求
        if status_code == 200:
            var sim_id = response_data.get("sim_id", "")
            var status = response_data.get("status", "")

            if status == "success":
                # 缓存结果
                var result = response_data.get("data", {})
                _cached_results[sim_id] = result
                _last_request_time["simulate"] = Time.get_unix_time_from_system()

                simulation_completed.emit(sim_id, result)
            else:
                simulation_error.emit("仿真失败: %s" % response_data.get("error", "未知错误"))
        else:
            simulation_error.emit("仿真请求失败: HTTP %d" % status_code)


func run_simulation(input_data: Dictionary) -> bool:
    """
    运行物流仿真

    Args:
        input_data: 仿真输入数据

    Returns:
        是否成功发送请求
    """
    if not _is_connected:
        simulation_error.emit("未连接到服务器")
        return false

    var url = "%s/api/simulate" % _base_url
    var headers = ["Content-Type: application/json"]

    # 转换输入数据为JSON
    var json_data = JSON.stringify(input_data)

    # 发送请求
    var error = _http_request.request(url, headers, HTTPClient.METHOD_POST, json_data)

    if error != OK:
        simulation_error.emit("发送仿真请求失败")
        return false

    print("仿真请求已发送")
    return true


func get_simulation_result(sim_id: String) -> Dictionary:
    """
    获取指定仿真结果

    Args:
        sim_id: 仿真ID

    Returns:
        仿真结果字典，如果不存在则返回空字典
    """
    # 首先检查缓存
    if _cached_results.has(sim_id):
        return _cached_results[sim_id].duplicate(true)

    # 从服务器获取
    var url = "%s/api/results/%s" % [_base_url, sim_id]
    var headers = ["Content-Type: application/json"]

    var error = _http_request.request(url, headers, HTTPClient.METHOD_GET)

    if error != OK:
        simulation_error.emit("获取结果请求失败")
        return {}

    # 注意：结果会通过异步信号返回
    # 这里返回空字典，实际结果通过simulation_completed信号获取
    return {}


func list_simulation_results() -> bool:
    """
    列出所有仿真结果

    Returns:
        是否成功发送请求
    """
    if not _is_connected:
        simulation_error.emit("未连接到服务器")
        return false

    var url = "%s/api/results" % _base_url
    var headers = ["Content-Type: application/json"]

    var error = _http_request.request(url, headers, HTTPClient.METHOD_GET)

    if error != OK:
        simulation_error.emit("发送结果列表请求失败")
        return false

    return true


func run_test_simulation() -> bool:
    """
    运行测试仿真

    Returns:
        是否成功发送请求
    """
    if not _is_connected:
        simulation_error.emit("未连接到服务器")
        return false

    var url = "%s/api/test" % _base_url
    var headers = ["Content-Type: application/json"]

    var error = _http_request.request(url, headers, HTTPClient.METHOD_GET)

    if error != OK:
        simulation_error.emit("发送测试请求失败")
        return false

    print("测试仿真请求已发送")
    return true


func set_server_address(address: String, port: int = 5000):
    """设置服务器地址"""
    server_address = address
    server_port = port
    _base_url = "%s:%d" % [server_address, server_port]

    # 重新连接
    if _is_connected:
        check_server_connection()


func get_server_status() -> Dictionary:
    """获取服务器状态信息"""
    if _cached_results.has("_server_status"):
        return _cached_results["_server_status"].duplicate(true)

    return {
        "is_connected": _is_connected,
        "server_address": _base_url,
        "cached_results": _cached_results.size(),
        "last_request_time": _last_request_time
    }


func clear_cache():
    """清除缓存结果"""
    _cached_results.clear()
    print("仿真结果缓存已清除")


# 辅助方法：创建测试输入数据
static func create_test_input() -> Dictionary:
    """创建测试输入数据"""
    return {
        "meta": {
            "sim_id": "godot_test_" + str(Time.get_unix_time_from_system()),
            "timestamp": Time.get_datetime_string_from_system()
        },
        "network": {
            "nodes": [
                {"id": "base", "name": "基地", "type": "hub", "capacity": 1000},
                {"id": "outpost", "name": "前哨", "type": "outpost", "capacity": 500}
            ],
            "edges": [
                {
                    "id": "road_1",
                    "from": "base",
                    "to": "outpost",
                    "distance": 100.0,
                    "condition": 0.8,
                    "danger_level": 0.1,
                    "blocked": false,
                    "one_way": false
                }
            ]
        },
        "inventory": {
            "base": {
                "supplies": {"ammo": 100, "fuel": 200},
                "equipment": {"truck": 2}
            }
        },
        "fleet_templates": {
            "truck": {
                "speed": 60.0,
                "capacity": 5.0,
                "fuel_consume": 0.2,
                "tags": ["轮式", "运输"]
            }
        },
        "tasks": [
            {
                "id": "supply_run",
                "type": "supply",
                "item": "ammo",
                "quantity": 50,
                "origin": "base",
                "destination": "outpost",
                "priority": 1
            }
        ],
        "global_modifiers": {
            "weather_factor": 1.0,
            "attrition_base": 0.02
        }
    }

# 工具函数：加载示例文件
static func load_example_data(example_name: String = "test_simple") -> Dictionary:
    """
    从示例文件加载数据

    Args:
        example_name: 示例文件名（不带扩展名）

    Returns:
        示例数据字典，如果失败则返回空字典
    """
    # 注意：在Godot中需要将JSON文件放入res://目录
    # 这里返回一个占位符，实际实现需要根据项目结构调整
    print("加载示例数据功能需要根据实际项目结构实现")
    return {}