"""
物流仿真UI界面 (GDScript)
提供用户界面与控制功能
"""
extends Control
class_name LogisticsSimulationUI

# 导出节点引用
@export var client: LogisticsSimulationClient:
    set(value):
        _disconnect_client_signals()
        client = value
        _connect_client_signals()

@export var network_view: Control
@export var result_display: Control
@export var task_list: Control

# UI控件引用（在场景中设置）
@onready var _server_status_label := $Panel/StatusBar/ServerStatus as Label
@onready var _simulation_status_label := $Panel/StatusBar/SimulationStatus as Label
@onready var _connect_button := $Panel/Buttons/ConnectButton as Button
@onready var _run_test_button := $Panel/Buttons/RunTestButton as Button
@onready var _input_editor := $Panel/Main/InputTab/InputEditor as TextEdit
@onready var _output_display := $Panel/Main/OutputTab/OutputDisplay as RichTextLabel
@onready var _sim_id_input := $Panel/Main/ControlTab/SimIdInput as LineEdit
@onready var _results_list := $Panel/Main/ControlTab/ResultsList as ItemList
@onready var _progress_bar := $Panel/StatusBar/ProgressBar as ProgressBar
@onready var _error_dialog := $ErrorDialog
@onready var _success_dialog := $SuccessDialog

# 状态变量
var _is_connected: bool = false
var _current_sim_id: String = ""
var _simulation_results: Dictionary = {}


func _ready():
    """UI初始化"""
    _setup_ui()
    _update_ui_state()

    # 如果没有设置client，尝试查找
    if not client:
        client = get_node_or_null("SimulationClient")
        if client:
            _connect_client_signals()


func _setup_ui():
    """设置UI初始状态"""
    # 设置文本框
    _input_editor.text = JSON.stringify(LogisticsSimulationClient.create_test_input(), "\t")
    _output_display.text = "[center]等待仿真结果...[/center]"

    # 连接按钮信号
    _connect_button.pressed.connect(_on_connect_button_pressed)
    _run_test_button.pressed.connect(_on_run_test_button_pressed)

    # 更新状态
    _update_server_status("正在初始化...", Color.YELLOW)


func _connect_client_signals():
    """连接客户端信号"""
    if client:
        client.simulation_completed.connect(_on_simulation_completed)
        client.simulation_error.connect(_on_simulation_error)
        client.connection_status_changed.connect(_on_connection_status_changed)
        client.server_response_received.connect(_on_server_response_received)


func _disconnect_client_signals():
    """断开客户端信号"""
    if client:
        client.simulation_completed.disconnect(_on_simulation_completed)
        client.simulation_error.disconnect(_on_simulation_error)
        client.connection_status_changed.disconnect(_on_connection_status_changed)
        client.server_response_received.disconnect(_on_server_response_received)


func _update_ui_state():
    """更新UI状态"""
    _connect_button.disabled = false
    _run_test_button.disabled = not _is_connected

    # 更新按钮文本
    _connect_button.text = "连接服务器" if not _is_connected else "已连接"


func _update_server_status(message: String, color: Color = Color.WHITE):
    """更新服务器状态显示"""
    _server_status_label.text = "服务器: " + message
    _server_status_label.add_theme_color_override("font_color", color)


func _update_simulation_status(message: String, color: Color = Color.WHITE):
    """更新仿真状态显示"""
    _simulation_status_label.text = "仿真: " + message
    _simulation_status_label.add_theme_color_override("font_color", color)


func _on_connect_button_pressed():
    """连接按钮按下"""
    if not _is_connected:
        _update_server_status("正在连接...", Color.YELLOW)
        client.check_server_connection()
    else:
        # 如果已连接，点击时刷新状态
        _update_server_status("检查连接...", Color.YELLOW)
        client.check_server_connection()


func _on_run_test_button_pressed():
    """运行测试按钮按下"""
    if not _is_connected:
        _show_error("请先连接服务器")
        return

    _run_test_simulation()


func _run_test_simulation():
    """运行测试仿真"""
    _update_simulation_status("正在运行测试...", Color.YELLOW)
    _progress_bar.visible = true
    _progress_bar.value = 0

    # 显示进度动画
    var tween = create_tween()
    tween.tween_property(_progress_bar, "value", 100, 2.0).set_trans(Tween.TRANS_LINEAR)

    # 发送测试请求
    var success = client.run_test_simulation()
    if not success:
        _progress_bar.visible = false
        _progress_bar.value = 0
        tween.stop()


func _run_custom_simulation():
    """运行自定义仿真"""
    # 解析输入文本
    var input_text = _input_editor.text
    var json = JSON.new()
    var error = json.parse(input_text)

    if error != OK:
        _show_error("输入JSON格式错误: " + json.get_error_message())
        return

    var input_data = json.get_data()

    # 验证必要字段
    if not input_data.has("tasks") or not input_data.get("tasks", []):
        _show_error("输入数据必须包含tasks数组")
        return

    # 运行仿真
    _update_simulation_status("正在运行仿真...", Color.YELLOW)
    _progress_bar.visible = true
    _progress_bar.value = 0

    var tween = create_tween()
    tween.tween_property(_progress_bar, "value", 100, 5.0).set_trans(Tween.TRANS_LINEAR)

    var success = client.run_simulation(input_data)
    if not success:
        _progress_bar.visible = false
        _progress_bar.value = 0
        tween.stop()


func _on_simulation_completed(sim_id: String, result: Dictionary):
    """仿真完成回调"""
    _current_sim_id = sim_id
    _simulation_results[sim_id] = result

    # 更新UI
    _progress_bar.visible = false
    _progress_bar.value = 0
    _update_simulation_status("完成: " + sim_id, Color.GREEN)

    # 显示结果
    _display_simulation_result(result)

    # 添加到结果列表
    _add_to_results_list(sim_id, result)

    # 更新网络视图（如果存在）
    if network_view and network_view.has_method("update_network"):
        network_view.update_network(result)

    # 更新任务列表（如果存在）
    if task_list and task_list.has_method("update_tasks"):
        task_list.update_tasks(result.get("task_results", []))

    # 显示成功对话框
    _success_dialog.dialog_text = "仿真完成!\nID: %s\n任务数: %d" % [
        sim_id,
        len(result.get("task_results", []))
    ]
    _success_dialog.popup_centered()


func _on_simulation_error(error_message: String):
    """仿真错误回调"""
    _progress_bar.visible = false
    _progress_bar.value = 0
    _update_simulation_status("错误", Color.RED)
    _show_error(error_message)


func _on_connection_status_changed(is_connected: bool):
    """连接状态改变回调"""
    _is_connected = is_connected

    if _is_connected:
        _update_server_status("已连接", Color.GREEN)
        # 获取结果列表
        client.list_simulation_results()
    else:
        _update_server_status("已断开", Color.RED)

    _update_ui_state()


func _on_server_response_received(status_code: int, response_data: Dictionary):
    """服务器响应回调"""
    print("服务器响应: HTTP %d" % status_code)

    # 处理结果列表响应
    if response_data.has("results"):
        _update_results_list(response_data["results"])


func _display_simulation_result(result: Dictionary):
    """显示仿真结果"""
    var output_text = ""

    # 基本信息
    var meta = result.get("meta", {})
    output_text += "[b]仿真结果[/b]\n"
    output_text += "ID: %s\n" % meta.get("sim_id", "unknown")
    output_text += "状态: %s\n" % meta.get("status", "unknown")
    output_text += "执行时间: %.2f秒\n\n" % meta.get("execution_time", 0)

    # 任务结果
    var task_results = result.get("task_results", [])
    output_text += "[b]任务结果 (%d)[/b]\n" % len(task_results)

    for task in task_results:
        var status_color = ""
        match task.get("status", ""):
            "completed":
                status_color = "[color=green]"
            "pending":
                status_color = "[color=yellow]"
            "failed":
                status_color = "[color=red]"
            _:
                status_color = "[color=gray]"

        output_text += "%s%s[/color] - %s (%.0f/%.0f)\n" % [
            status_color,
            task.get("status", "unknown").to_upper(),
            task.get("task_id", "unknown"),
            task.get("arrived_quantity", 0),
            task.get("quantity", 0)
        ]

    # 库存更新
    var inventory = result.get("updated_inventory", {})
    if inventory:
        output_text += "\n[b]库存更新[/b]\n"
        for node_id, node_data in inventory:
            output_text += "  %s:\n" % node_id
            for category, items in node_data:
                for item, quantity in items:
                    output_text += "    %s: %.1f\n" % [item, quantity]

    # 日志
    var logs = result.get("logs", [])
    if logs:
        output_text += "\n[b]日志 (%d)[/b]\n" % len(logs)
        for i in range(min(logs.size(), 10)):  # 显示最多10条日志
            var log = logs[i]
            var level_color = "[color=yellow]"
            if log.get("level") == "ERROR":
                level_color = "[color=red]"
            elif log.get("level") == "INFO":
                level_color = "[color=green]"

            output_text += "%s%s[/color]: %s\n" % [
                level_color,
                log.get("level", "INFO"),
                log.get("msg", "")
            ]

        if logs.size() > 10:
            output_text += "... 还有 %d 条日志\n" % (logs.size() - 10)

    _output_display.text = output_text


func _add_to_results_list(sim_id: String, result: Dictionary):
    """添加到结果列表"""
    var meta = result.get("meta", {})
    var display_text = "%s - %s" % [
        sim_id,
        meta.get("timestamp", "unknown").substr(0, 16)
    ]

    _results_list.add_item(display_text)
    _results_list.set_item_metadata(_results_list.item_count - 1, sim_id)


func _update_results_list(results: Array):
    """更新结果列表"""
    _results_list.clear()

    for result_info in results:
        var sim_id = result_info.get("sim_id", "")
        var timestamp = result_info.get("timestamp", "")
        var status = result_info.get("status", "")

        var display_text = "%s - %s" % [
            sim_id,
            timestamp.substr(0, 16) if timestamp else "unknown"
        ]

        var item_idx = _results_list.add_item(display_text)
        _results_list.set_item_metadata(item_idx, sim_id)

        # 设置状态颜色
        var color = Color.WHITE
        match status:
            "success":
                color = Color.GREEN
            "partial":
                color = Color.YELLOW
            "error":
                color = Color.RED

        _results_list.set_item_custom_fg_color(item_idx, color)


func _show_error(message: String):
    """显示错误消息"""
    _error_dialog.dialog_text = message
    _error_dialog.popup_centered()


# 公共方法
func load_example_data(example_name: String = "test_simple"):
    """加载示例数据到输入编辑器"""
    var example_data = LogisticsSimulationClient.load_example_data(example_name)
    if example_data:
        _input_editor.text = JSON.stringify(example_data, "\t")
        _show_success("示例数据加载成功")
    else:
        _show_error("示例数据加载失败")


func clear_results():
    """清除结果"""
    _simulation_results.clear()
    _results_list.clear()
    _output_display.text = "[center]结果已清除[/center]"
    _show_success("结果已清除")


func _show_success(message: String):
    """显示成功消息"""
    _success_dialog.dialog_text = message
    _success_dialog.popup_centered()