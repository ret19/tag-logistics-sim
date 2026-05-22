# 物流仿真引擎 — JSON 编写指南（Python 命令行）

> 用这份指南，你不需要 Godot、不需要前端，直接在终端里跑仿真。

---

## 一、5 分钟跑起来

### 安装依赖

```bash
pip install flask flask-cors networkx pydantic
```

### 跑你的第一个仿真

```bash
cd logistics-sim
PYTHONPATH=. python -c "
from src.core.simulator import run_simulation
import json

result = run_simulation({
    'meta': {'sim_id': 'hello_world'},
    'network': {
        'nodes': [
            {'id': 'A', 'name': '仓库', 'capacity': 1000},
            {'id': 'B', 'name': '前线', 'capacity': 500}
        ],
        'edges': [
            {'id': 'AB', 'from': 'A', 'to': 'B', 'distance': 80}
        ]
    },
    'inventory': {
        'A': {'supplies': {'弹药': 500}, 'equipment': {'卡车': 2}}
    },
    'fleet_templates': {
        '卡车': {'speed': 60, 'capacity': 5, 'fuel_consume': 0.3, 'tags': ['wheeled', 'transport']}
    },
    'tasks': [{
        'id': 't1', 'type': 'supply', 'item': '弹药', 'quantity': 10,
        'origin': 'A', 'destination': 'B', 'priority': 1
    }],
    'global_modifiers': {'weather_factor': 1.0, 'attrition_base': 0.02}
})

print(json.dumps(result, indent=2, ensure_ascii=False))
"
```

你会看到类似这样的输出：

```json
{
  "meta": { "sim_id": "hello_world", "status": "success" },
  "task_results": [
    {
      "task_id": "t1",
      "status": "completed",
      "arrived_quantity": 9.84,
      "time_taken": 1.33,
      "route": ["A", "B"],
      "fleet_instance_used": "卡车_1"
    }
  ],
  "updated_inventory": {
    "A": { "supplies": { "弹药": 490 } },
    "B": { "supplies": { "弹药": 9.84 } }
  },
  "fleet_status": { "卡车_1": { "state": "idle", "location": "B" } },
  "logs": []
}
```

运输完成——10 吨弹药从仓库运到前线，路上损耗 0.16 吨，耗时 1.33 小时。卡车现在停在 B。

---

## 二、另一个运行方式：Web API

```bash
cd logistics-sim
PYTHONPATH=. python web_interface/web_server.py
```

另开终端：

```bash
curl -X POST http://127.0.0.1:5000/api/simulate \
  -H "Content-Type: application/json" \
  -d @my_scenario.json
```

---

## 三、输入 JSON 全字段说明

```jsonc
{
  // ── 元数据（可选）──
  "meta": {
    "sim_id": "随便写个名字"       // 日志追踪用，不填会自动生成
  },

  // ── 路网 ──
  "network": {
    "nodes": [                     // 据点列表
      {
        "id": "A",                 // 唯一 ID，全小写下划线
        "name": "仓库",            // 显示名（中文 OK）
        "capacity": 1000,          // 最大库存（吨），仅作上限参考
        "tags": ["hub"]            // 标签数组，可选（默认 []）
      }
    ],
    "edges": [                     // 路线列表
      {
        "id": "AB",                // 唯一 ID
        "from": "A",              // 起点 node ID
        "to": "B",                // 终点 node ID
        "distance": 80,           // 距离（公里）
        "tags": ["highway"],       // 路线标签，可选
        "one_way": false           // 单向？默认 false
      }
    ]
  },

  // ── 初始库存 ──
  "inventory": {
    "A": {                         // node ID
      "supplies": {                // 物资 → 吨数
        "弹药": 500,
        "燃料": 1000
      },
      "equipment": {               // 运力模板 → 数量
        "卡车": 2
      }
    },
    "B": {}                        // 空据点可以省略或写 {}
  },

  // ── 运力模板 ──
  "fleet_templates": {
    "卡车": {
      "speed": 60,                 // 速度 km/h
      "capacity": 5,               // 载重 吨
      "fuel_consume": 0.3,         // 每公里油耗
      "tags": ["wheeled", "transport"]
    },
    "直升机": {
      "speed": 250,
      "capacity": 2,
      "fuel_consume": 2.5,
      "tags": ["flight", "transport"]
    }
  },

  // ── 任务列表 ──
  "tasks": [
    {
      "id": "task_001",
      "type": "supply",            // 固定写 "supply"
      "item": "弹药",              // 物资名，必须在 inventory.supplies 中存在
      "quantity": 10,              // 运输量
      "origin": "A",              // 起点 node ID
      "destination": "B",         // 终点 node ID
      "priority": 1,               // 越大越优先（可选，默认 1）

      // ── 高级字段（可选）──
      "assigned_fleet": "卡车",            // 指定运力模板名
      "assigned_specific_fleet_id": "卡车_1", // 指定具体运力实例
      "route_override": ["A", "C", "B"]    // 强制走指定路径
    }
  ],

  // ── 全局参数（可选，有默认值）──
  "global_modifiers": {
    "weather_factor": 1.0,         // 天气速度修正（<1 = 减速）
    "attrition_base": 0.02,        // 基础损耗率（每百公里）
    "attrition_limit": 0.3,        // 单边损耗率上限
    "load_time_hours": 1.0,        // 装载耗时
    "unload_time_hours": 1.0       // 卸载耗时
  },

  // ── 标签规则（可选，不用标签可以省略整块）──
  "rules": {
    "edge_modifiers": [            // 路况修正
      {
        "id": "highway_boost",
        "condition": {
          "edge_tags": ["highway"],
          "fleet_tags": ["wheeled"]
        },
        "effect": { "speed_multiplier": 1.3 }
      }
    ],
    "attrition_rules": [           // 损耗规则
      {
        "id": "perishable_decay",
        "condition": { "item_tags": ["perishable"] },
        "effect": { "extra_attrition": 0.08 }
      }
    ],
    "movement_rules": [            // 通行规则
      {
        "id": "wheeled_needs_road",
        "condition": {
          "edge_tags_exclude": ["highway", "dirt_road"],
          "fleet_tags": ["wheeled"]
        },
        "effect": { "can_pass": false }
      }
    ]
  },

  // ── 物资标签映射（有规则时需要）──
  "item_tags": {
    "弹药": ["ammo", "hazardous"],
    "食品": ["food", "perishable"]
  }
}
```

---

## 四、输出 JSON 全字段说明

```jsonc
{
  "meta": {
    "sim_id": "hello_world",
    "status": "success",           // success | partial | failed
    "execution_time": 0.001,       // 秒
    "timestamp": "2026-05-16T..."
  },

  "task_results": [                // 每个任务的结果
    {
      "task_id": "task_001",
      "status": "completed",       // completed | failed | pending
      "arrived_quantity": 9.84,    // 实际到达吨数（已扣损耗）
      "time_taken": 1.33,          // 耗时（小时）
      "route": ["A", "B"],         // 实际走的路径
      "fleet_instance_used": "卡车_1",
      "loss_details": null         // 或 {"attrition": 0.16, "cause": ["road_condition"]}
    }
  ],

  "updated_inventory": {           // 仿真后的库存状态
    "A": { "supplies": { "弹药": 490 } },
    "B": { "supplies": { "弹药": 9.84 } }
  },

  "fleet_status": {                // 仿真后的运力状态
    "卡车_1": {
      "template": "卡车",
      "location": "B",
      "state": "idle",
      "eta": 0,
      "fuel_remaining": 99.6
    }
  },

  "pending_tasks": [],             // 等待执行的任务
  "logs": [                        // 信息/警告/错误
    { "level": "INFO", "msg": "任务 task_001 完成" }
  ]
}
```

---

## 五、三种调度模式

### 全自动（什么都不指定）

```json
{ "id": "t1", "type": "supply", "item": "弹药", "quantity": 10,
  "origin": "A", "destination": "B", "priority": 1 }
```

引擎自己选运力、自己寻路。适合大多数场景。

### 半自动（指定运力模板）

```json
{ "id": "t1", "type": "supply", "item": "弹药", "quantity": 10,
  "origin": "A", "destination": "B", "priority": 1,
  "assigned_fleet": "卡车" }
```

引擎只用"卡车"模板的运力，但路径仍自动寻路。"我想用直升机但不是必须哪个驾驶员"。

### 完全手动（指定具体运力 + 路径）

```json
{ "id": "t1", "type": "supply", "item": "弹药", "quantity": 10,
  "origin": "A", "destination": "B", "priority": 1,
  "assigned_specific_fleet_id": "卡车_2",
  "route_override": ["A", "C", "B"] }
```

引擎完全不决策，只做结算。"让卡车_2 走 A→C→B 这条路，告诉我损耗和时间"。

---

## 六、标签规则速查

### condition 怎么写

| 字段 | 语义 | 例 |
|------|------|-----|
| `edge_tags` | 路线**全部**有 | `["highway", "patrolled"]` → 公路且巡逻覆盖 |
| `edge_tags_any` | 路线**任意**有 | `["exposed_to_ambush", "flood_risk"]` → 伏击区或洪水区 |
| `edge_tags_exclude` | 路线**不能**有 | `["highway"]` → 非公路 |
| `fleet_tags` | 运力**全部**有 | `["wheeled"]` → 轮式车辆 |
| `fleet_tags_exclude` | 运力**不能**有 | `["all_terrain", "flight"]` → 非全地形且非飞行器 |
| `item_tags` | 物资**全部**有 | `["hazardous"]` → 危险品 |

所有 condition 字段是 **AND** 关系——全部满足才触发。

### effect 怎么写

| 规则文件 | 可用的 effect 字段 |
|---------|-------------------|
| `movement_rules` | `can_pass`（false=阻断）、`can_land`（false=飞行器不能起降）、`max_concurrent`（最大并发数）、`speed_multiplier` |
| `edge_modifiers` | `speed_multiplier`（累乘）、`extra_attrition`（累加） |
| `attrition_rules` | `extra_attrition`（累加）、`can_destroy`（true=可能被摧毁） |

### 裁决顺序

```
第 0 层 movement_rules → 能不能走？阻断 → 后面不看了
第 1 层 edge_modifiers → 走多快？路上加损耗？
第 2 层 attrition_rules → 货损多少？会不会被毁？
```

---

## 七、完整示例：链式运输

### 场景

仓库 A → 中转站 C → 前线 B。公路 A→C 和 C→B 是好路，B→A 有一条泥泞的单向山路。有卡车和骡马两种运力。

### 输入 JSON

```jsonc
{
  "meta": { "sim_id": "chain_demo" },
  "network": {
    "nodes": [
      { "id": "A", "name": "仓库", "capacity": 1000 },
      { "id": "C", "name": "中转站", "capacity": 300 },
      { "id": "B", "name": "前线", "capacity": 200 }
    ],
    "edges": [
      { "id": "AC", "from": "A", "to": "C", "distance": 60, "tags": ["highway"] },
      { "id": "CB", "from": "C", "to": "B", "distance": 40, "tags": ["highway"] },
      { "id": "BA", "from": "B", "to": "A", "distance": 35, "tags": ["dirt_road", "mountain"], "one_way": true }
    ]
  },
  "inventory": {
    "A": { "supplies": { "弹药": 200 }, "equipment": { "卡车": 1, "驮马": 1 } }
  },
  "fleet_templates": {
    "卡车": { "speed": 60, "capacity": 5, "fuel_consume": 0.3, "tags": ["wheeled", "transport"] },
    "驮马": { "speed": 15, "capacity": 1, "fuel_consume": 0, "tags": ["pack_animal", "transport", "all_terrain"] }
  },
  "tasks": [
    { "id": "t1", "type": "supply", "item": "弹药", "quantity": 4, "origin": "A", "destination": "B", "priority": 1 }
  ],
  "item_tags": { "弹药": ["ammo", "hazardous"] },
  "rules": {
    "movement_rules": [
      { "id": "wheeled_needs_road", "condition": { "edge_tags_exclude": ["highway", "dirt_road"], "fleet_tags": ["wheeled"] }, "effect": { "can_pass": false } }
    ],
    "edge_modifiers": [
      { "id": "highway_boost", "condition": { "edge_tags": ["highway"], "fleet_tags": ["wheeled"] }, "effect": { "speed_multiplier": 1.3 } },
      { "id": "pack_mountain_bonus", "condition": { "fleet_tags": ["pack_animal"], "edge_tags": ["mountain"] }, "effect": { "speed_multiplier": 1.2 } }
    ],
    "attrition_rules": [
      { "id": "hazardous_road", "condition": { "item_tags": ["hazardous"] }, "effect": { "extra_attrition": 0.03 } }
    ]
  },
  "global_modifiers": { "weather_factor": 1.0, "attrition_base": 0.02 }
}
```

### 跑这个场景

```bash
PYTHONPATH=. python -c "
from src.core.simulator import run_simulation
import json
with open('examples/chain_demo.json', encoding='utf-8') as f:
    result = run_simulation(json.load(f))
print(json.dumps(result, indent=2, ensure_ascii=False))
"
```

卡车从 A 出发，走 A→C→B 公路（1.67 小时），弹药到达。骡马闲置——因为卡车更快且公路可达。

---

## 八、常见错误

| 症状 | 原因 |
|------|------|
| 任务 status=failed，没有报错 | 物资不存在、运力不够、或所有路线被规则阻断 |
| `pending_tasks` 里有任务 | 当前没有合适的空闲运力，任务排队了 |
| "无法找到路径" | 规则阻断了所有路线，或 one_way 方向不匹配 |
| 仿真返回空 result | JSON 字段名拼写错误，Pydantic 拒收 |

## 九、CLI 模式

```bash
PYTHONPATH=. python -c "
from src.core.simulator import main
import sys
sys.argv = ['', '--input', 'my_input.json', '--output', 'my_output.json']
main()
"
```

也支持直接 `python main.py --input in.json --output out.json`。

---

## 十、从哪里开始

1. 复制第一节的代码，跑通你的第一个仿真
2. 改 `tasks` 数组里的 `quantity`、`origin`、`destination`，看输出怎么变
3. 加第二个据点、加一条 route、加一种物资
4. 加一条规则——比如 `"食品"` 带 `perishable` 标签，写一条 `attrition_rule` 给易腐品加损耗
5. 把输入写成 `.json` 文件，用 CLI 模式跑

---

## 十一、规则实战指南：从想法到 JSON

> 这一章不讲"有哪些字段"，讲"我想实现 X，JSON 怎么写"。
> 字段参考见第六章。

### 11.1 30 秒理解规则引擎

```
任务来了
  │
  ▼
第 0 层  movement_rules  ──→  能不能走？     阻断 → 换路
  │          （通过？）
  ▼
第 1 层  edge_modifiers   ──→  走多快？路上损耗？
  │
  ▼
第 2 层  attrition_rules  ──→  货物损耗多少？会不会被毁？
  │
  ▼
结算：时间、损耗、到达数量
```

一条规则 = 一个 `condition`（什么时候触发）+ 一个 `effect`（触发后做什么）。多条规则同时命中 → 效果叠加。

### 11.2 我能控制什么

按"你想做什么"组织。以下所有片段可以直接复制到你的 `rules` 块里。

---

#### 11.2.1 控制寻路：禁止通行

**"卡车不能走没有公路的路线"**

```json
{ "id": "wheeled_needs_road",
  "condition": { "edge_tags_exclude": ["highway", "dirt_road"], "fleet_tags": ["wheeled"] },
  "effect": { "can_pass": false } }
```

规则类型：`movement_rules`

引擎寻路时会自动排除被阻断的边，走其他路。

**"危险品不能走隧道"**

```json
{ "id": "no_tunnel_hazmat",
  "condition": { "edge_tags": ["tunnel"], "item_tags": ["hazardous"] },
  "effect": { "blocked": true } }
```

规则类型：`edge_modifiers`

`blocked` 和 `can_pass: false` 效果相同，但 `blocked` 放在 `edge_modifiers` 里更自然——它是路况的一部分。

---

#### 11.2.2 控制运输速度

**"公路上轮式车开快 30%"**

```json
{ "id": "highway_speed_boost",
  "condition": { "edge_tags": ["highway"], "fleet_tags": ["wheeled"] },
  "effect": { "speed_multiplier": 1.3 } }
```

规则类型：`edge_modifiers`

**"暴风雨减速 50%"（全局天气）**

不需要规则，直接在 `global_modifiers` 里设：

```json
"global_modifiers": { "weather_factor": 0.5 }
```

**"骡马在山路反而比平地快"**

```json
{ "id": "pack_mountain_bonus",
  "condition": { "edge_tags": ["mountain"], "fleet_tags": ["pack_animal"] },
  "effect": { "speed_multiplier": 1.2 } }
```

规则类型：`movement_rules` 或 `edge_modifiers` 均可生效。

多条速度修正同时命中 → **叠乘**。比如 `weather_factor=0.5` + `speed_multiplier=1.3` + `speed_multiplier=0.8` → 实际速度 × 0.5 × 1.3 × 0.8。

---

#### 11.2.3 控制货物损耗

**"易腐品每百公里额外损耗 8%"**

```json
{ "id": "perishable_decay",
  "condition": { "item_tags": ["perishable"] },
  "effect": { "extra_attrition": 0.08 } }
```

规则类型：`attrition_rules`

**"危险品在未巡逻路段损耗更高"**

```json
{ "id": "hazardous_ambush_risk",
  "condition": { "item_tags": ["hazardous"], "edge_tags_exclude": ["patrolled"] },
  "effect": { "extra_attrition": 0.05 } }
```

规则类型：`attrition_rules`

**"巡逻路线降低损耗"（负值 = 保护效果）**

```json
{ "id": "patrol_protection",
  "condition": { "edge_tags": ["patrolled"], "fleet_tags": ["armed"] },
  "effect": { "extra_attrition": -0.02 } }
```

规则类型：`attrition_rules`

**"特定货物在特定路段可能被毁"**

```json
{ "id": "fuel_ambush_destroy",
  "condition": { "item_tags": ["fuel"], "edge_tags": ["ambush_zone"] },
  "effect": { "extra_attrition": 0.15, "can_destroy": true } }
```

规则类型：`attrition_rules`

`can_destroy: true` 会在损耗原因里标记 `"destroyed"`，表示货物可能被摧毁而非普通损耗。

多条损耗规则叠加 → **额外损耗累加**。基础损耗 = `attrition_base × (路段距离 / 100)`，加上所有命中的 `extra_attrition` 之和。

---

#### 11.2.4 控制运力起降（据点准入）

**"直升机只能降落在有 airfield 标签的据点"**

```json
{ "id": "helo_needs_airfield",
  "condition": { "fleet_tags": ["flight"], "depot_tags_exclude": ["airfield"] },
  "effect": { "can_land": false } }
```

规则类型：`movement_rules`

`can_land` 仅在 `fleet_tags` 包含 `"flight"` 时生效，对地面运力无效。

**"船只只能停靠港口"**

```json
{ "id": "ship_needs_port",
  "condition": { "fleet_tags": ["naval"], "depot_tags_exclude": ["port"] },
  "effect": { "can_land": false } }
```

---

#### 11.2.5 控制并行上限（拥堵限制）

**"单车道同时只能走 1 辆车"**

```json
{ "id": "single_lane_limit",
  "condition": { "edge_tags": ["single_lane"] },
  "effect": { "max_concurrent": 1 } }
```

规则类型：`movement_rules`

**"高速公路最多并行 5 辆"**

```json
{ "id": "highway_concurrency",
  "condition": { "edge_tags": ["highway"] },
  "effect": { "max_concurrent": 5 } }
```

多条规则命中同一条边 → 取**最严格**的限制（最小值）。`max_concurrent: 0` 表示不限制。

---

#### 11.2.6 条件触发时机：依赖全局状态

**"士气低于 30 时，易腐品损耗翻倍"**

```json
{ "id": "low_morale_spoilage",
  "condition": { "item_tags": ["perishable"], "game_state": "morale < 30" },
  "effect": { "extra_attrition": 0.10 } }
```

规则类型：`attrition_rules`

**"第 5 天后山区封锁，禁止通行"**

```json
{ "id": "mountain_lockdown_day5",
  "condition": { "edge_tags": ["mountain"], "game_state": "day >= 5" },
  "effect": { "can_pass": false } }
```

规则类型：`movement_rules`

**"拥有制空权时飞行速度 +20%"**

```json
{ "id": "air_superiority_boost",
  "condition": { "fleet_tags": ["flight"], "game_state": "flag:air_superiority" },
  "effect": { "speed_multiplier": 1.2 } }
```

规则类型：`edge_modifiers`

然后在输入 JSON 的顶层设：

```json
"game_state": { "morale": 75, "day": 3, "flag:air_superiority": 1 }
```

表达式语法详见 11.4 节。

---

### 11.3 条件筛选字段速查

| 我想按……筛选 | 用这个字段 | edge_modifiers | attrition_rules | movement_rules |
|-------------|-----------|:---:|:---:|:---:|
| 路线必须有某标签 | `edge_tags` | ✅ | ✅ | ✅ |
| 路线有任一标签 | `edge_tags_any` | ✅ | ✅ | ✅ |
| 路线不能有某标签 | `edge_tags_exclude` | ✅ | ✅ | ✅ |
| 运力必须有某标签 | `fleet_tags` | ✅ | ✅ | ✅ |
| 运力有任一标签 | `fleet_tags_any` | ✅ | ✅ | ✅ |
| 运力不能有某标签 | `fleet_tags_exclude` | ✅ | ✅ | ✅ |
| 货物必须有某标签 | `item_tags` | ✅ | ✅ | ❌ |
| 货物有任一标签 | `item_tags_any` | ✅ | ✅ | ❌ |
| 货物不能有某标签 | `item_tags_exclude` | ✅ | ✅ | ❌ |
| 据点必须有某标签 | `depot_tags` | ❌ | ❌ | ✅ |
| 据点不能有某标签 | `depot_tags_exclude` | ❌ | ❌ | ✅ |
| 全局状态条件 | `game_state` | ✅ | ✅ | ✅ |

> ⚠️ **最常见的坑**：把 `item_tags` 写在 `movement_rules` 里。不会报错，但条件**静默不生效**。
> 原因：movement 层只关心"能不能走"，不关心"装了什么货"。货物相关的筛选请写在 `attrition_rules` 或 `edge_modifiers` 里。

### 11.4 game_state 表达式完全指南

在 `condition` 里写 `"game_state": "表达式"`，让规则只在特定时机触发。

表达式由引擎内置的求值器解析，支持：

#### 比较运算

```
"morale > 50"
"funds >= 1000"
"command_points <= 3"
"day == 5"
"morale != 0"
```

变量名直接写，从输入 JSON 的 `game_state` 字段取值。变量不存在时当作 0。

#### 逻辑组合

```
"morale > 30 and funds >= 500"
"day < 3 or morale >= 80"
```

**and** / **or** / **not** 都支持。

#### 括号嵌套

```
"(morale > 50 and funds > 1000) or day <= 2"
```

#### 旗帜检查

```
"flag:air_superiority"
```

在 `game_state` 里设 `"flag:air_superiority": 1`（>0 即为真，0 或不存为假）。

```
"not flag:embargo"
```

#### 空表达式

`""` 或省略 `game_state` 字段 → 表示"始终满足"，不限制。

#### 错误处理

表达式写错了（语法错误、变量名拼错、非数字比较）→ 求值器返回 `false`，规则**不会触发**。这是保守策略——宁可规则不生效，也不错杀。

### 11.5 规则效果叠加规则

多条规则同时命中同一条边/同一个任务时，效果如何合并？

| 效果字段 | 合并方式 | 示例 |
|---------|---------|------|
| `speed_multiplier` | **叠乘** | 命中 1.3 + 命中 0.8 → 1.3 × 0.8 = 速 × 1.04 |
| `extra_attrition` | **累加** | 命中 +0.05 + 命中 +0.08 → 额外损耗 +0.13 |
| `blocked` / `can_pass` | **一票否决** | 任意规则阻断 → 阻断 |
| `can_destroy` | **一票通过** | 任意规则设为 true → 可摧毁 |
| `max_concurrent` | **取最小值** | 命中 5 + 命中 2 → 限制为 2（0=不限，被忽略） |

### 11.6 调不生效时的排查顺序

1. **标签拼写是否一致？** — 检查 `edge.tags`、`fleet_templates.xxx.tags`、`item_tags`、规则 condition 里的标签，是否大小写/下划线一致
2. **规则类型对不对？** — 阻断写在了 `edge_modifiers` 还是 `movement_rules`？（effect 里用 `blocked` vs `can_pass` 均可，但 condition 字段集不同）
3. **在 movement_rules 里写了 item_tags？** — 见 11.3 表的 ❌ 行
4. **game_state 表达式写对了没？** — 拼写错误 → 静默返回 false，规则不触发
5. **规则 JSON 的字段名拼写？** — `edge_tags` 不是 `edge_tag`，`fleet_tags` 不是 `fleet_tag`

### 11.7 完整场景：两条规则配合

**场景**：山区地形，卡车不能走泥路，骡马在山路反而快，易腐品额外损耗。

```json
"rules": {
  "movement_rules": [
    { "id": "truck_no_dirt",
      "condition": { "edge_tags": ["dirt_road"], "fleet_tags": ["wheeled"] },
      "effect": { "can_pass": false } },
    { "id": "pack_mountain_boost",
      "condition": { "edge_tags": ["mountain"], "fleet_tags": ["pack_animal"] },
      "effect": { "speed_multiplier": 1.2 } }
  ],
  "edge_modifiers": [
    { "id": "highway_boost",
      "condition": { "edge_tags": ["highway"], "fleet_tags": ["wheeled"] },
      "effect": { "speed_multiplier": 1.3 } }
  ],
  "attrition_rules": [
    { "id": "food_spoilage",
      "condition": { "item_tags": ["perishable"] },
      "effect": { "extra_attrition": 0.08 } },
    { "id": "hazardous_penalty",
      "condition": { "item_tags": ["hazardous"], "edge_tags_exclude": ["patrolled"] },
      "effect": { "extra_attrition": 0.05 } }
  ]
}
```

这个配置下：
- 卡车自动避开泥路，走公路时加速 30%
- 骡马在山路速度 ×1.2
- 食品（标签 `perishable`）无论走什么路都多损耗 8%
- 危险品在未巡逻路段再多损耗 5%

你只需要给路网打上 `highway`/`dirt_road`/`mountain`/`patrolled` 标签，给货物打上 `perishable`/`hazardous` 标签，引擎自动做出以上所有决策。
