"""
Regression tests: covering all critical bugs found during code review
"""
import sys
from pathlib import Path

# Add src/ to Python path (use parents[2] from tests/regression/)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.algorithms.tag_matcher import TagMatcher, _eval_game_state_condition
from src.algorithms.path_planner import PathPlanner
from src.algorithms.attrition_calculator import AttritionCalculator
from src.core.inventory_manager import InventoryManager
from src.core.task_processor import TaskProcessor
from src.core.simulator import SimulationEngine, run_simulation
from src.models.data_models import (
    InputData, Network, Node, Edge, FleetTemplate, Task, GlobalModifiers,
    RulesData, Rule, RuleCondition, RuleEffect
)
from src.models.fleet_manager import FleetManager

passed = 0
failed = 0

def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        print(f"  [FAIL] {name}  -- {detail}")


# ============================================================
# P1: max_concurrent 取 min（最严格限制），0 表示不限制
# ============================================================
print("\n=== P1: max_concurrent ===")
matcher = TagMatcher({
    "movement_rules": [
        {"id": "strict", "condition": {"edge_tags": ["highway"]},
         "effect": {"max_concurrent": 2}},
        {"id": "loose",  "condition": {},
         "effect": {"max_concurrent": 5}},
    ]
})
r = matcher.evaluate_movement(["highway"], ["transport"])
check("highway + general → min(2,5)=2", r["max_concurrent"] == 2,
      f"got {r['max_concurrent']}")

# unlimited + limited = limited
matcher2 = TagMatcher({
    "movement_rules": [
        {"id": "unlimited", "condition": {}, "effect": {"max_concurrent": 0}},
        {"id": "limited",   "condition": {}, "effect": {"max_concurrent": 3}},
    ]
})
r2 = matcher2.evaluate_movement([], ["transport"])
check("0=unlimited + 3 → 3", r2["max_concurrent"] == 3,
      f"got {r2['max_concurrent']}")


# ============================================================
# P2: 表达式解析异常返回 False（对齐 Godot）
# ============================================================
print("\n=== P2: expression error handling ===")
check("bogus expression → False",
      not _eval_game_state_condition("morale > fifty", {"morale": 50}))
check("valid expression → True",
      _eval_game_state_condition("morale > 30", {"morale": 50}))
check("valid expression → False",
      not _eval_game_state_condition("funds < 10", {"funds": 50}))


# ============================================================
# P3: 边容量泄漏 — 资源锁定失败时应释放
# ============================================================
print("\n=== P3: edge capacity leak ===")
fm = FleetManager()
fm.initialize_from_inventory(
    {"A": {"supplies": {"ammo": 100}, "equipment": {"truck_m35": 2}}},
    {"truck_m35": FleetTemplate(speed=60, capacity=5, fuel_consume=0.3, tags=["transport"])}
)
net = Network(nodes=[
    Node(id="A", name="A", capacity=100), Node(id="B", name="B", capacity=100)
], edges=[
    Edge(id="AB", from_node="A", to_node="B", distance=50, blocked=False)
])
pp = PathPlanner(net)
im = InventoryManager({"A": {"supplies": {}}, "B": {"supplies": {}}})
tp = TaskProcessor(im, fm, pp, GlobalModifiers())
task = Task(id="t1", type="supply", item="nonexistent", quantity=50,
            origin="A", destination="B", priority=1)
result, ok = tp.process_task(task)
# After failing due to no supplies, edge usage should be 0
usage = fm._edge_usage.get("AB", 0)
check("edge capacity released after lock failure", usage == 0,
      f"edge 'AB' usage = {usage}")


# ============================================================
# P4: 行驶时间纳入 movement 速度修正
# ============================================================
print("\n=== P4: movement speed in travel time ===")
matcher3 = TagMatcher({
    "edge_modifiers": [{"id": "e1", "condition": {},
                        "effect": {"speed_multiplier": 0.5}}],
    "movement_rules": [{"id": "m1", "condition": {},
                         "effect": {"speed_multiplier": 0.8}}],
})
edges = [Edge(id="AB", from_node="A", to_node="B", distance=100)]
tmpl = FleetTemplate(speed=60, capacity=5, fuel_consume=0.3, tags=["transport"])
time_no_rules = AttritionCalculator.calculate_travel_time_with_tags(
    edges, tmpl, 1.0, ["transport"], [], None, {})
time_with_rules = AttritionCalculator.calculate_travel_time_with_tags(
    edges, tmpl, 1.0, ["transport"], [], matcher3, {})
# With both edge(0.5) and movement(0.8): speed = 60 * 0.5 * 0.8 = 24
# time = 100/24 = 4.167
expected_time = 100 / (60 * 0.5 * 0.8)
check("movement speed multiplier applied",
      abs(time_with_rules - expected_time) < 0.01,
      f"expected {expected_time:.3f}, got {time_with_rules:.3f}")
check("tagless same as no rules",
      abs(time_no_rules - 100/60) < 0.01,
      f"expected {100/60:.3f}, got {time_no_rules:.3f}")


# ============================================================
# P5+P7+P8: 半自动 origin 检查 + ASSIGNED 不可用 + transport 常量
# ============================================================
print("\n=== P5+P7+P8: semi-auto + ASSIGNED + transport tag ===")
fm2 = FleetManager()
fm2.initialize_from_inventory(
    {"A": {"supplies": {"ammo": 100}, "equipment": {"truck_m35": 1}}},
    {"truck_m35": FleetTemplate(speed=60, capacity=5, fuel_consume=0.3, tags=["transport"])}
)
tp2 = TaskProcessor(InventoryManager(
    {"A": {"supplies": {"ammo": 100}}, "B": {"supplies": {}}}),
    fm2, pp, GlobalModifiers())
# Semi-auto with tagged fleet at origin → should work
task2 = Task(id="t2", type="supply", item="ammo", quantity=4,
             origin="A", destination="B", priority=1, assigned_fleet="truck_m35")
result2, ok2 = tp2.process_task(task2)
check("semi-auto with transport tag at origin → success",
      ok2, f"status={result2.status}")

# P7: ASSIGNED fleet shouldn't be available
# After task2, fleet should be IDLE (completed). Now assign a task but don't complete.
fm3 = FleetManager()
fm3.initialize_from_inventory(
    {"A": {"supplies": {"ammo": 200}, "equipment": {"truck_m35": 1}}},
    {"truck_m35": FleetTemplate(speed=60, capacity=5, fuel_consume=0.3, tags=["transport"])}
)
tp3 = TaskProcessor(InventoryManager(
    {"A": {"supplies": {"ammo": 200}}, "B": {"supplies": {}}}),
    fm3, pp, GlobalModifiers())
# Lock the fleet
fleet = fm3.get_fleet_by_id("truck_m35_1")
fleet.assign_task("t_locked", 50)
check("ASSIGNED fleet not available",
      len(fm3.get_available_fleets("A")) == 0,
      f"got {len(fm3.get_available_fleets('A'))}")


# ============================================================
# P6: 失败任务不在 pending_tasks 中
# ============================================================
print("\n=== P6: failed tasks not in pending ===")
result = run_simulation({
    "meta": {"sim_id": "p6_test"},
    "network": {"nodes": [
        {"id": "A", "name": "A", "capacity": 100},
        {"id": "B", "name": "B", "capacity": 100},
    ], "edges": [
        {"id": "AB", "from": "A", "to": "B", "distance": 50, "condition": 0.8, "blocked": False}
    ]},
    "inventory": {"A": {"supplies": {}}},  # no supplies → task will fail
    "fleet_templates": {"truck_m35": {"speed": 60, "capacity": 5, "fuel_consume": 0.3, "tags": ["transport"]}},
    "tasks": [{"id": "t_fail", "type": "supply", "item": "ammo", "quantity": 10,
               "origin": "A", "destination": "B", "priority": 1}],
    "global_modifiers": {"weather_factor": 1.0, "attrition_base": 0.02}
})
pending = result.get("pending_tasks", [])
check("failed task not in pending_tasks", len(pending) == 0,
      f"pending_tasks={pending}")


# ============================================================
# 综合: 链式拓扑 + 单向边
# ============================================================
print("\n=== Integration: chain topology + one-way ===")
matcher = TagMatcher({
    "edge_modifiers": [
        {"id": "block_dirt", "condition": {"edge_tags": ["dirt_road"], "fleet_tags_exclude": ["all_terrain"]},
         "effect": {"blocked": True}},
    ],
    "movement_rules": [
        {"id": "highway_boost", "condition": {"edge_tags": ["highway"]},
         "effect": {"speed_multiplier": 1.3}},
    ]
})

net = Network(nodes=[
    Node(id="A", name="A", capacity=100),
    Node(id="C", name="C", capacity=100),
    Node(id="B", name="B", capacity=100),
], edges=[
    Edge(id="AC", from_node="A", to_node="C", distance=50,
         tags=["highway"], blocked=False),
    Edge(id="CB", from_node="C", to_node="B", distance=50,
         tags=["highway"], blocked=False),
    Edge(id="BA", from_node="B", to_node="A", distance=30,
         tags=["dirt_road"], blocked=False, one_way=True),
])
pp = PathPlanner(net)
path, dist = pp.find_shortest_path_with_tags(
    "A", "B", fleet_tags=["transport"], item_tags=[], tag_matcher=matcher
)
check("multi-hop A→C→B found", path == ["A", "C", "B"], f"got {path}")

# One-way: B→A one-way road exists, but B→A is one_way direction
# So B→A via direct edge should work
path2, d2 = pp.find_shortest_path_with_tags(
    "B", "A", fleet_tags=["transport"], item_tags=[], tag_matcher=matcher
)
# B→A direct should fail because edge BA is one_way from B to A
# So B→A via B→C→A should... wait, C to A has no edge. Let me think.
# Edges: A→C, C→B (both highway), B→A (dirt, one_way from B to A)
# So B→A: dirt_road is one_way B→A, so this should work (direction matches)
check("B→A avoids blocked dirt road (goes via C)", path2 == ["B", "C", "A"], f"got {path2}")

# Dirt road + no all_terrain → blocked by tag rule
# A→B via A→C→B works (highway)
# A→B direct edge doesn't exist
# A→B via A→... "direct" A→? The dirt road is B→A one_way, so A→B via dirt is wrong direction
# So A→B must go A→C→B
check("A→B multi-hop avoids blocked dirt", path == ["A", "C", "B"])


# ============================================================
print(f"\n{'='*50}")
print(f"Results: {passed} passed, {failed} failed")
if failed:
    sys.exit(1)
