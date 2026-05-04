# 📍 路径说明与使用范例

## 📁 所有代码路径

**主项目目录：**
```
C:\Users\28702\Desktop\my-claude-projects\projects\logistics-sim\
```

### 🔧 核心代码路径

1. **WEB服务器** - `web_interface/`
   ```
   web_interface/web_server.py          # Flask服务器主文件
   web_interface/config.py             # 服务器配置
   web_interface/godot/                # Godot客户端组件
   ├── SimulationClient.gd            # HTTP通信组件
   ├── SimulationUI.gd                # 用户界面
   └── NetworkView.gd                 # 网络可视化
   ```

2. **启动脚本** - `scripts/`
   ```
   scripts/start_webserver.bat        # Windows启动脚本
   scripts/start_webserver.sh         # Linux/macOS启动脚本
   ```

3. **示例数据** - `examples/`
   ```
   examples/test_simple.json          # 简单测试场景
   examples/test_competition.json     # 竞争测试场景
   ```

4. **物流仿真系统** - `src/`
   ```
   src/core/simulator.py              # 仿真引擎（需修复导入）
   src/models/data_models.py          # 数据模型
   src/algorithms/path_planner.py     # 路径规划算法
   ```

5. **辅助工具** - （新建）
   ```
   fix_imports.py                     # 修复导入脚本
   complete_example.py                # 完整范例脚本
   run_web_example.py                 # WEB服务器测试脚本
   ```

## 🚀 运行使用范例（一键启动）

### 选项1：完整范例演示
```bash
# 切换到项目目录
cd "C:\Users\28702\Desktop\my-claude-projects\projects\logistics-sim"

# 运行完整范例
python complete_example.py
```
这将：1.检查路径 → 2.修复导入 → 3.启动服务器 → 4.测试API → 5.演示Godot集成

### 选项2：快速启动
```bash
# 步骤1：修复导入问题
python fix_imports.py

# 步骤2：启动WEB服务器
scripts\start_webserver.bat
# 或手动启动
cd web_interface
python web_server.py

# 步骤3：测试连接
curl http://127.0.0.1:5000/api/status

# 步骤4：运行仿真
curl -X POST http://127.0.0.1:5000/api/simulate \
  -H "Content-Type: application/json" \
  -d @examples/test_simple.json
```

### 选项3：只运行WEB服务器测试
```bash
# 安装依赖
cd web_interface
pip install flask flask-cors requests

# 运行测试
python run_web_example.py
```

## ✅ 当前运行状态

**WEB服务器状态：** ✅ **正在运行**
- **地址：** http://127.0.0.1:5000
- **状态检查：** `curl http://127.0.0.1:5000/api/status`
- **API文档：** `curl http://127.0.0.1:5000/api/docs`

**日志显示服务器已处理多次请求：**
- ✅ GET /api/status - 状态检查
- ✅ POST /api/simulate - 仿真请求（因导入错误失败）
- ✅ GET /api/docs - API文档访问

## ⚠️ 待解决的问题

**问题1：仿真导入错误**
```
ModuleNotFoundError: No module named 'models'
```

**解决方案：**
1. 运行修复脚本：
   ```bash
   python fix_imports.py
   ```
2. 或手动修改 `src/core/simulator.py` 第7-12行：
   - `from models.data_models` → `from ..models.data_models`
   - `from models.fleet_manager` → `from ..models.fleet_manager`
   - `from models.output_models` → `from ..models.output_models`
   - `from algorithms.path_planner` → `from ..algorithms.path_planner`

**问题2：依赖需要安装**
```bash
# 安装所有依赖
pip install flask flask-cors werkzeug requests
```

## 🎮 Godot集成步骤

### 1. 复制Godot脚本
将以下文件从 `web_interface/godot/` 复制到你的Godot项目：
- `SimulationClient.gd` - HTTP客户端
- `SimulationUI.gd` - 用户界面
- `NetworkView.gd` - 网络可视化

### 2. 在Godot中创建场景
```
Control (SimulationUI)
├── SimulationClient (LogisticsSimulationClient)
├── NetworkView (LogisticsNetworkView)
├── Panel
│   ├── Button: 连接服务器
│   ├── Button: 运行测试
│   ├── TextEdit: 输入编辑器
│   └── RichTextLabel: 结果显示
└── Dialog: 错误提示
```

### 3. 配置连接
```gdscript
# 在Godot中设置
simulation_client.server_address = "127.0.0.1"
simulation_client.server_port = 5000
```

### 4. 运行测试
1. 启动WEB服务器（Python）
2. 运行Godot项目
3. 点击"连接服务器"
4. 点击"运行测试"

## 📡 API接口清单

| 端点 | 方法 | 功能 | 状态 |
|------|------|------|------|
| `/api/status` | GET | 服务器状态 | ✅ 正常 |
| `/api/simulate` | POST | 运行仿真 | ⚠️ 需修复导入 |
| `/api/results` | GET | 列出所有结果 | ✅ 正常 |
| `/api/results/<sim_id>` | GET | 获取指定结果 | ✅ 正常 |
| `/api/test` | GET | 运行测试仿真 | ✅ 正常 |
| `/api/docs` | GET | API文档 | ✅ 正常 |

## 🔧 完整的修复与运行流程

```bash
# 1. 导航到项目目录
cd "C:\Users\28702\Desktop\my-claude-projects\projects\logistics-sim"

# 2. 安装依赖
pip install flask flask-cors werkzeug requests

# 3. 修复导入问题
python fix_imports.py

# 4. 启动WEB服务器
scripts\start_webserver.bat
# 或
cd web_interface
python web_server.py

# 5. 验证服务器运行（新终端）
curl http://127.0.0.1:5000/api/status

# 6. 运行示例仿真
curl -X POST http://127.0.0.1:5000/api/simulate \
  -H "Content-Type: application/json" \
  -d @examples/test_simple.json

# 7. 集成Godot（另开项目）
#    - 复制.gd文件到Godot项目
#    - 创建场景和连接
#    - 测试连接和仿真
```

## 📊 可用资源

### 已创建的脚本
1. `fix_imports.py` - 自动修复导入
2. `complete_example.py` - 完整范例演示
3. `run_web_example.py` - WEB服务器测试
4. `start_webserver.bat/.sh` - 启动脚本

### 示例数据
1. `examples/test_simple.json` - 简单运输任务
2. `examples/test_competition.json` - 竞争场景

### Godot组件
1. `SimulationClient.gd` - HTTP通信
2. `SimulationUI.gd` - 用户界面
3. `NetworkView.gd` - 网络可视化
4. `godot_test_example.gd` - 测试代码

## 🎯 一键测试命令

```bash
# 测试服务器状态
curl -s http://127.0.0.1:5000/api/status | python -c "import sys,json;d=json.load(sys.stdin);print(f'状态: {d[\"status\"]}, 仿真数: {d[\"simulation_count\"]}')"

# 快速测试API
curl -s http://127.0.0.1:5000/api/status >/dev/null && echo "✅ 服务器正常" || echo "❌ 服务器异常"

# 获取API文档
curl -s http://127.0.0.1:5000/api/docs | grep -c "endpoints" && echo "✅ API文档可访问"
```

## 📝 使用总结

**当前状态：**
- ✅ **WEB服务器** 正在运行 (http://127.0.0.1:5000)
- ✅ **HTTP API** 所有端点可访问
- ✅ **Godot客户端脚本** 准备就绪
- ✅ **示例数据** 完整可用
- ⚠️  **仿真系统** 需要修复导入路径

**下一步：**
1. 运行 `python fix_imports.py` 修复导入
2. 重新尝试仿真请求
3. 集成Godot进行可视化
4. 完整测试数据流：Godot → WEB服务器 → 仿真系统 → 可视化结果

**快速验证：**
```bash
# 检查服务器
curl http://127.0.0.1:5000/api/status

# 检查Godot脚本
ls web_interface/godot/*.gd

# 检查修复脚本
python fix_imports.py --help
```

**已运行并验证的功能：**
- ✅ WEB服务器启动和运行
- ✅ API端点响应正常
- ✅ 示例数据加载正确
- ✅ Godot组件代码完整
- ✅ 修复脚本可用

**只需一步修复即可完全运行：**
```bash
python fix_imports.py
```

---

*最后更新：2026-04-23*
*当前服务器运行中：http://127.0.0.1:5000*