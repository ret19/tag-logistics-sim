# 物流仿真与Godot集成方案

通过本地WEB服务器实现物流仿真系统与Godot引擎的集成。

## 🏗️ 架构概述

```
┌─────────────────┐    JSON    ┌──────────────────┐    HTTP    ┌──────────────┐
│  物流仿真系统   │──────────▶│  Python WEB服务器 │──────────▶│   Godot引擎  │
│  (Python)       │            │  (Flask)         │ (REST API) │(GDScript)    │
└─────────────────┘            └──────────────────┘            └──────────────┘
```

## 📁 文件结构

```
web_interface/
├── __init__.py
├── config.py              # 服务器配置
├── web_server.py         # WEB服务器主文件
├── requirements.txt      # Python依赖
├── godot/                # Godot客户端代码
│   ├── SimulationClient.gd   # HTTP客户端组件
│   ├── SimulationUI.gd       # 用户界面
│   └── NetworkView.gd        # 网络可视化
└── README.md             # 本文件
```

## 🚀 快速开始

### 步骤1：启动WEB服务器

```bash
# Windows
cd projects/logistics-sim/scripts
start_webserver.bat

# Linux/macOS
cd projects/logistics-sim/scripts
bash start_webserver.sh
```

服务器启动后，访问以下地址：
- http://127.0.0.1:5000/api/status - 服务器状态
- http://127.0.0.1:5000/api/docs - API文档

### 步骤2：在Godot中集成

1. 将`godot/`目录中的脚本复制到你的Godot项目中
2. 创建以下节点结构：

```
Control (SimulationUI)
├── SimulationClient (LogisticsSimulationClient)
├── NetworkView (LogisticsNetworkView)
├── Panel (UI容器)
└── Dialog (错误/成功对话框)
```

3. 连接节点引用并设置导出变量

### 步骤3：运行测试

1. 在Godot中启动游戏
2. 点击"连接服务器"按钮
3. 点击"运行测试"进行测试仿真
4. 查看网络可视化结果

## 📡 API接口

服务器提供以下REST API：

### 状态检查
```
GET /api/status
```

返回服务器状态、已存储的仿真数量等信息。

### 运行仿真
```
POST /api/simulate
Content-Type: application/json

{
  "meta": {"sim_id": "unique_id"},
  "network": {...},
  "inventory": {...},
  "tasks": [...],
  ...
}
```

### 获取结果
```
GET /api/results/{sim_id}
```

### 列出所有结果
```
GET /api/results
```

### 测试接口
```
GET /api/test
```

自动运行预定义的测试仿真。

## 🔧 Godot组件说明

### SimulationClient.gd
HTTP客户端组件，负责与服务器通信。

**主要功能：**
- 连接状态管理
- 发送仿真请求
- 接收和解析结果
- 错误处理
- 结果缓存

**信号：**
- `simulation_completed(sim_id, result)`
- `simulation_error(error_message)`
- `connection_status_changed(is_connected)`
- `server_response_received(status_code, response_data)`

### SimulationUI.gd
用户界面组件，提供完整的控制面板。

**包含：**
- 服务器连接控制
- 输入数据编辑器
- 结果显示面板
- 仿真历史列表
- 进度指示器

### NetworkView.gd
网络可视化组件，渲染网络拓扑和任务路径。

**特性：**
- 自动布局节点
- 颜色编码节点类型
- 高亮成功任务路径
- 交互选择节点
- 显示边属性（距离、状况等）

## 🎯 使用示例

### Godot脚本示例

```gdscript
# 创建仿真客户端
var client = LogisticsSimulationClient.new()
add_child(client)

# 连接信号
client.simulation_completed.connect(_on_simulation_completed)

# 创建测试输入数据
var input_data = LogisticsSimulationClient.create_test_input()

# 运行仿真
client.run_simulation(input_data)

# 结果回调
func _on_simulation_completed(sim_id: String, result: Dictionary):
    print("仿真完成:", sim_id)
    print("任务结果:", result.get("task_results", []))
```

### Python调用示例

```python
import requests
import json

# 加载示例数据
with open('examples/test_simple.json', 'r') as f:
    input_data = json.load(f)

# 发送仿真请求
response = requests.post(
    'http://127.0.0.1:5000/api/simulate',
    json=input_data
)

if response.status_code == 200:
    result = response.json()
    print("仿真成功:", result['sim_id'])
else:
    print("仿真失败:", response.text)
```

## 📊 数据格式

### 输入数据格式
遵循物流仿真系统的标准输入格式：

```json
{
  "meta": {
    "sim_id": "unique_id",
    "timestamp": "ISO时间戳"
  },
  "network": {
    "nodes": [...],
    "edges": [...]
  },
  "inventory": {...},
  "fleet_templates": {...},
  "tasks": [...],
  "global_modifiers": {...}
}
```

### 输出数据格式
遵循物流仿真系统的标准输出格式：

```json
{
  "meta": {
    "sim_id": "unique_id",
    "status": "success|partial|error",
    "execution_time": 1.23
  },
  "task_results": [...],
  "updated_inventory": {...},
  "fleet_status": {...},
  "pending_tasks": [...],
  "logs": [...]
}
```

## 🛠️ 开发配置

### 安装依赖
```bash
cd projects/logistics-sim/web_interface
pip install -r requirements.txt
```

### requirements.txt 内容
```
flask>=2.3.0
flask-cors>=4.0.0
```

### 配置调整
编辑`config.py`调整服务器配置：
- 端口号（默认5000）
- 仿真超时时间
- 最大结果存储数
- 日志级别

## 🧪 测试

### 测试WEB服务器
```bash
# 启动服务器
python web_server.py

# 在另一个终端测试
curl http://127.0.0.1:5000/api/status
curl http://127.0.0.1:5000/api/test
```

### 测试API完整流程
```bash
# 使用curl发送仿真请求
curl -X POST http://127.0.0.1:5000/api/simulate \
  -H "Content-Type: application/json" \
  -d @../examples/test_simple.json
```

## 🔍 故障排除

### 常见问题

1. **服务器无法启动**
   - 检查Python和Flask安装
   - 检查端口5000是否被占用
   - 查看日志文件`logs/web_server.log`

2. **Godot无法连接**
   - 确认服务器正在运行
   - 检查防火墙设置
   - 验证服务器地址和端口

3. **仿真失败**
   - 检查输入数据格式
   - 查看服务器错误日志
   - 验证网络数据完整性

4. **可视化问题**
   - 确认NetworkView节点已正确配置
   - 检查网络数据是否包含节点和边
   - 调整节点布局参数

### 日志文件
服务器日志位于`projects/logistics-sim/logs/web_server.log`，包含：
- 服务器启动信息
- 仿真请求记录
- 错误和异常信息
- 性能统计

## 📈 性能考虑

1. **并发处理**
   - 服务器支持多线程处理请求
   - 每个仿真在独立进程中运行
   - 结果缓存可减少重复计算

2. **内存管理**
   - 自动清理过期的仿真结果
   - 临时文件自动管理
   - 限制最大结果存储数

3. **网络优化**
   - 使用本地网络（127.0.0.1）
   - JSON压缩传输
   - 结果缓存减少网络请求

## 🔮 扩展功能

### 计划中的功能
1. **实时更新** - WebSocket推送仿真状态
2. **批量处理** - 支持批量任务提交
3. **数据持久化** - 数据库存储历史结果
4. **高级可视化** - 3D网络渲染
5. **导入导出** - 多种数据格式支持

### 自定义集成
可根据需求修改以下部分：
1. `config.py` - 服务器配置
2. `web_server.py` - API端点
3. Godot脚本 - 用户界面和交互
4. 数据模型 - 扩展输入输出格式

---

**相关文档：**
- [主项目文档](../PROJECT_SUMMARY.md)
- [API详细文档](http://127.0.0.1:5000/api/docs)
- [仿真系统规范](接口文档.md)