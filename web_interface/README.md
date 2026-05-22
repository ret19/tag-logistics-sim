# 物流仿真 Web API

通过 Flask REST API 运行物流仿真，支持 HTTP 请求提交仿真任务、查询结果。

## 架构

```
┌──────────────────┐     POST /api/simulate      ┌──────────────────┐
│  客户端           │ ──────────────────────────▶ │  Flask Web 服务器  │
│  (curl / Python)  │ ◀────────────────────────── │  (127.0.0.1:5000) │
└──────────────────┘      JSON 响应                └──────────────────┘
```

## 文件结构

```
web_interface/
├── __init__.py
├── config.py          # 服务器配置（端口、超时、结果存储上限）
├── web_server.py      # Flask 应用 + 6 个 API 端点
└── README.md          # 本文件
```

## 快速开始

```bash
cd logistics-sim-oss
PYTHONPATH=. python web_interface/web_server.py
```

输出：

```
启动物流仿真WEB服务器 (v1.0)
监听地址: http://127.0.0.1:5000
```

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/status` | GET | 服务器状态、已存储结果数 |
| `/api/simulate` | POST | 提交仿真任务（JSON body） |
| `/api/results/<sim_id>` | GET | 获取指定仿真结果 |
| `/api/results` | GET | 列出所有已存储结果 |
| `/api/test` | GET | 运行预置测试仿真（使用 `examples/test_simple.json`） |
| `/api/docs` | GET | API 文档摘要 |

## 使用示例

### curl

```bash
# 检查服务器
curl http://127.0.0.1:5000/api/status

# 提交仿真
curl -X POST http://127.0.0.1:5000/api/simulate \
  -H "Content-Type: application/json" \
  -d @examples/test_simple.json

# 查看结果（用返回的 sim_id 替换）
curl http://127.0.0.1:5000/api/results/test_simple_001
```

### Python

```python
import requests

with open("examples/test_simple.json", encoding="utf-8") as f:
    data = json.load(f)

resp = requests.post("http://127.0.0.1:5000/api/simulate", json=data)
print(resp.json())
```

## 配置调整

编辑 `config.py`：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `PORT` | 5000 | 监听端口 |
| `SIMULATION_TIMEOUT` | 30 | 单次仿真超时（秒） |
| `MAX_RESULTS_STORED` | 100 | 内存中最多保留的结果数 |
| `MAX_RESULTS_AGE` | 3600 | 结果过期时间（秒） |
| `SAVE_TEMP_FILES` | False | 是否保存临时输入文件（调试用） |
| `USE_SUBPROCESS_FALLBACK` | True | 直接调用失败时是否回退到子进程模式 |

## 调用模式

服务器优先使用**进程内直接调用**（导入 `src.core.simulator`），失败时自动回退到**子进程模式**（通过 `main.py` 调用）。对用户透明，无需关心。

## 故障排除

| 问题 | 检查 |
|------|------|
| 服务器无法启动 | 端口 5000 是否被占用；`pip install flask flask-cors` |
| 仿真超时 | 增大 `config.py` 中的 `SIMULATION_TIMEOUT` |
| 返回 400 错误 | 请求 body 是否为合法 JSON、`Content-Type` 是否设为 `application/json` |
| 结果查不到 | 结果可能已过期清理（默认保留 1 小时） |

日志写入 `logs/web_server.log`。
