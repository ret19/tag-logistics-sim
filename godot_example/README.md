# Godot物流仿真示例项目

这是一个演示如何集成物流仿真WEB服务器的Godot示例项目。

## 🎮 快速开始

### 步骤1：启动WEB服务器
```bash
cd ../web_interface
python web_server.py
```

### 步骤2：打开Godot项目
1. 使用Godot 4.x打开此文件夹
2. 运行项目（F5）

### 步骤3：使用仿真界面
1. 点击"连接服务器"
2. 点击"运行测试"
3. 查看网络可视化结果

## 📁 项目结构

```
godot_example/
├── project.godot          # Godot项目文件
├── main.tscn             # 主场景
├── main.gd               # 主脚本
├── scenes/               # 场景文件
│   └── SimulationUI.tscn # 仿真UI场景
├── scripts/              # GDScript脚本
│   ├── SimulationClient.gd  # HTTP客户端（从web_interface复制）
│   ├── SimulationUI.gd      # UI界面（从web_interface复制）
│   └── NetworkView.gd       # 网络可视化（从web_interface复制）
└── README.md              # 本文件
```

## 🔧 手动设置步骤

如果不想使用完整项目，可以手动设置：

### 1. 复制GDScript文件
将以下文件从`web_interface/godot/`复制到Godot项目的`scripts/`目录：
- `SimulationClient.gd`
- `SimulationUI.gd`
- `NetworkView.gd`

### 2. 创建UI场景
1. 新建Control节点
2. 添加Script并设置为`SimulationUI.gd`
3. 创建子节点：
   - Control (NetworkView)
   - HTTPRequest (用于SimulationClient内部使用)

### 3. 配置节点引用
在SimulationUI脚本的导出变量中设置：
- `client`: 指向SimulationClient节点
- `network_view`: 指向NetworkView节点
- `result_display`: 指向RichTextLabel节点

### 4. 构建UI控件
添加以下UI控件：
- Button: 连接服务器
- Button: 运行测试
- TextEdit: 输入数据编辑器
- RichTextLabel: 结果显示器
- ProgressBar: 进度条
- ItemList: 结果列表
- TwoDialog: 错误和成功弹窗

## 📡 功能演示

### 连接测试
1. 点击"连接服务器"按钮
2. 查看状态栏是否显示"已连接"
3. 如果连接失败，检查服务器是否运行

### 仿真测试
1. 点击"运行测试"按钮
2. 观察进度条
3. 查看网络可视化更新
4. 查看结果显示

### 自定义仿真
1. 在输入编辑器中修改JSON数据
2. 运行自定义仿真
3. 分析结果

## 🎨 UI布局建议

### 主面板布局
```
┌─────────────────────────────────────┐
│ 状态栏 [服务器状态] [仿真状态]       │
├─────────────────────────────────────┤
│ ┌───────┐ ┌───────────────────────┐ │
│ │控制面板│ │   网络可视化区域      │ │
│ │       │ │                       │ │
│ │       │ │                       │ │
│ │       │ │                       │ │
│ └───────┘ └───────────────────────┘ │
├─────────────────────────────────────┤
│ ┌──────────┐ ┌──────────┐         │ │
│ │ 输入面板  │ │ 输出面板  │         │ │
│ └──────────┘ └──────────┘         │ │
└─────────────────────────────────────┘
```

### 控制面板内容
```
控制面板
├── 服务器地址：[127.0.0.1:5000]
├── [连接服务器] [断开连接]
├── [运行测试] [清除结果]
├── 仿真历史：
│   ├── sim_20240423_143022
│   ├── sim_20240423_143125
│   └── ...
└── 当前仿真：sim_20240423_143245
```

## 🔗 集成到现有项目

### 最小集成
```gdscript
# 在你的脚本中添加：
var simulation_client = LogisticsSimulationClient.new()

func _ready():
    add_child(simulation_client)
    simulation_client.simulation_completed.connect(_on_simulation_completed)

func run_simulation_task(task_data: Dictionary):
    var input_data = {
        "tasks": [task_data],
        # ... 其他必要字段
    }
    simulation_client.run_simulation(input_data)

func _on_simulation_completed(sim_id: String, result: Dictionary):
    print("任务完成:", result.get("task_results", []))
```

### 状态监听
```gdscript
# 监听服务器状态
simulation_client.connection_status_changed.connect(
    func(is_connected: bool):
        if is_connected:
            show_notification("已连接到仿真服务器")
        else:
            show_warning("仿真服务器连接断开")
)
```

## 🐛 故障排除

### Godot常见问题

1. **脚本编译错误**
   - 确保使用Godot 4.x
   - 检查GDScript语法
   - 确认节点引用正确

2. **HTTP请求失败**
   - 检查服务器是否运行
   - 验证服务器地址
   - 查看Godot控制台错误信息

3. **UI布局问题**
   - 检查锚点和边距设置
   - 确认控件大小
   - 测试不同分辨率

4. **网络可视化不显示**
   - 验证网络数据是否正确传递
   - 检查NetworkView节点是否可见
   - 查看draw()函数是否被调用

### 调试技巧

1. **启用调试输出**
   ```gdscript
   # 在SimulationClient.gd中
   print("请求URL:", url)
   print("响应状态:", response_code)
   ```

2. **检查数据格式**
   ```gdscript
   # 打印输入数据
   print("输入数据:", JSON.stringify(input_data))
   ```

3. **验证节点连接**
   ```gdscript
   # 检查信号连接
   print("信号已连接:", client.simulation_completed.is_connected(_on_simulation_completed))
   ```

## 📈 性能优化

### Godot端优化
1. **结果缓存** - 减少重复网络请求
2. **分批处理** - 大量数据分批显示
3. **UI延迟更新** - 避免每帧更新
4. **纹理复用** - 网络节点共享纹理

### 网络优化
1. **压缩传输** - 启用gzip压缩
2. **增量更新** - 只传输变化数据
3. **连接复用** - 保持HTTP连接

## 🚀 下一步

1. **扩展可视化** - 添加3D效果、动画
2. **增强交互** - 拖拽节点、实时更新
3. **数据持久化** - 保存仿真历史
4. **多人协作** - 多客户端共享仿真

---

**相关资源：**
- [WEB服务器文档](../web_interface/README.md)
- [API接口文档](http://127.0.0.1:5000/api/docs)
- [仿真系统文档](../PROJECT_SUMMARY.md)