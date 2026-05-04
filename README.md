# FOB 物流仿真系统

基于《FOB》物流仿真核心规范文档 v1.1 实现。

## 功能特性

- 纯函数设计：每次调用独立计算，不依赖历史状态
- 多控制模式：支持全自动、半自动、完全手动三种控制层级
- 确定性输出：确保每次运行结果可复现
- 模块化设计：易于扩展和修改
- 完整日志记录：支持调试和问题追踪

## 安装

```bash
pip install -r requirements.txt
```

## 使用说明

### 命令行模式

```bash
python src/main.py --input data/input.json --output data/output.json
```

### Python模块模式

```python
from src.core.simulator import run_simulation

with open('data/input.json', 'r') as f:
    input_data = json.load(f)

result = run_simulation(input_data)
```

## 项目结构

```
logistics_simulation/
├── src/                    # 源代码
│   ├── core/              # 核心仿真逻辑
│   ├── models/            # 数据模型定义
│   ├── algorithms/        # 算法实现
│   └── utils/             # 工具函数
├── tests/                 # 测试用例
├── examples/              # 使用示例
├── data/                  # 测试数据
├── requirements.txt       # 依赖包
└── README.md             # 本文档
```

## 输入输出格式

参考规范文档 §3 和 §5。

## License

MIT