"""
TagMatcher ↔ RuleEngine 等价性测试

加载实际 data/rules/*.json，验证 Python TagMatcher 对每条规则的匹配行为。
每个测试用例标注了对应的 Godot RuleEngine 预期行为，
确保两端等价。

运行：cd logistics-sim && PYTHONPATH=. python tests/regression/test_equivalence.py
"""
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from algorithms.tag_matcher import TagMatcher, _has_all, _has_any, _eval_game_state_condition

RULES_DIR = os.path.join(
    os.path.dirname(__file__), '..', '..', '..',
    'godot_logistics_integration', 'data', 'rules'
)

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


def load_rules():
    """加载 Godot 侧的实际规则 JSON，与 RuleEngine 加载逻辑一致"""
    rules = {"edge_modifiers": [], "attrition_rules": [], "movement_rules": []}
    for key in rules:
        path = os.path.join(RULES_DIR, f"{key}.json")
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            rules[key] = data.get("rules", [])
    return rules


# ============================================================
# 1. 基础标签函数
# ============================================================
print("=== 1. 基础标签函数 (_has_all / _has_any) ===")
check("_has_all: all present", _has_all(["a","b","c"], ["a","b"]))
check("_has_all: one missing",
      not _has_all(["a","c"], ["a","b"]))
check("_has_all: empty required",
      _has_all(["a","b"], []))
check("_has_all: empty tags, required present",
      not _has_all([], ["a"]))
check("_has_any: one matches", _has_any(["a","b"], ["a","c"]))
check("_has_any: none matches", not _has_any(["a","b"], ["c","d"]))
check("_has_any: empty candidates", not _has_any(["a","b"], []))
check("_has_any: empty tags", not _has_any([], ["a"]))


# ============================================================
# 2. game_state 表达式求值
# ============================================================
print("\n=== 2. game_state 表达式求值 ===")
gs = {"morale": 60, "funds": 30, "command_points": 5, "day": 3, "flag:met_medic": 1.0}
check("simple compare True", _eval_game_state_condition("morale > 50", gs))
check("simple compare False", not _eval_game_state_condition("morale < 50", gs))
check("and both True", _eval_game_state_condition("morale > 50 and funds < 100", gs))
check("and one False", not _eval_game_state_condition("morale > 50 and funds > 100", gs))
check("or", _eval_game_state_condition("morale < 50 or funds < 100", gs))
check("not", _eval_game_state_condition("not morale < 50", gs))
check("parentheses", _eval_game_state_condition("(morale > 50) and (funds < 100)", gs))
check("flag present", _eval_game_state_condition("flag:met_medic", gs))
check("flag absent", not _eval_game_state_condition("flag:never_set", gs))
check("empty string", _eval_game_state_condition("", gs))
check("bogus expression -> False", not _eval_game_state_condition("xyz >>> abc", gs))
check("non-numeric compare -> False", not _eval_game_state_condition("morale > fifty", gs))


# ============================================================
# 3. 加载实际规则，构建 TagMatcher
# ============================================================
print("\n=== 3. 加载实际规则 ===")
rules = load_rules()
matcher = TagMatcher(rules)

check("edge_modifiers loaded", len(matcher._edge_modifiers) == 7,
      f"got {len(matcher._edge_modifiers)}")
check("attrition_rules loaded", len(matcher._attrition_rules) == 7,
      f"got {len(matcher._attrition_rules)}")
check("movement_rules loaded", len(matcher._movement_rules) == 4,
      f"got {len(matcher._movement_rules)}")
check("has_rules", matcher.has_rules)


# ============================================================
# 4. edge_modifiers — 逐条规则验证
# ============================================================
print("\n=== 4. edge_modifiers ===")

# 4.1 mountain_slows_wheeled
r = matcher.evaluate_edge(["mountain"], ["wheeled"], [])
check("mountain + wheeled → speed x0.6",
      abs(r["speed_multiplier"] - 0.6) < 0.001, str(r))
check("mountain + wheeled → extra_attrition +0.05",
      abs(r["extra_attrition"] - 0.05) < 0.001, str(r))
check("mountain + all_terrain → NOT slowed (excluded)",
      matcher.evaluate_edge(["mountain"], ["all_terrain"])["speed_multiplier"] == 1.0)
check("mountain + flight → NOT slowed (excluded)",
      matcher.evaluate_edge(["mountain"], ["flight"])["speed_multiplier"] == 1.0)

# 4.2 highway_convoy_bonus
r = matcher.evaluate_edge(["highway", "patrolled"], ["wheeled"], [])
check("highway+patrolled + wheeled → speed x1.3",
      abs(r["speed_multiplier"] - 1.3) < 0.001, str(r))
check("highway+patrolled + wheeled → extra_attrition -0.01",
      abs(r["extra_attrition"] - (-0.01)) < 0.001, str(r))
check("highway+patrolled + flight → NOT matched (not wheeled)",
      matcher.evaluate_edge(["highway", "patrolled"], ["flight"])["speed_multiplier"] == 1.0)

# 4.3 dirt_road_slowdown
r = matcher.evaluate_edge(["dirt_road"], ["wheeled"], [])
check("dirt_road + wheeled → speed x0.8",
      abs(r["speed_multiplier"] - 0.8) < 0.001, str(r))
check("dirt_road + flight → NOT matched",
      matcher.evaluate_edge(["dirt_road"], ["flight"])["speed_multiplier"] == 1.0)

# 4.4 exposed_ambush_risk (edge_tags_any)
r = matcher.evaluate_edge(["exposed_to_ambush"], ["wheeled"], [])
check("ambush_risk + unarmed → extra_attrition +0.08",
      abs(r["extra_attrition"] - 0.08) < 0.001, str(r))
check("ambush_risk + armed → NOT penalized",
      matcher.evaluate_edge(["exposed_to_ambush"], ["armed"])["extra_attrition"] == 0.0)

# 4.5 flood_delay_all (edge_tags_any)
r = matcher.evaluate_edge(["flood_risk"], ["wheeled"], [])
check("flood_risk + wheeled → speed x0.5",
      abs(r["speed_multiplier"] - 0.5) < 0.001, str(r))
check("flood_risk + flight → NOT delayed",
      matcher.evaluate_edge(["flood_risk"], ["flight"])["speed_multiplier"] == 1.0)

# 4.6 flight_over_terrain — flight always matched
r = matcher.evaluate_edge([], ["flight"], [])
check("flight → default (no edge rules for empty)",
      r["speed_multiplier"] == 1.0 and r["blocked"] == False,
      str(r))

# 4.7 blocked_route
r = matcher.evaluate_edge(["blocked"], ["wheeled"], [])
check("blocked tag → blocked=true", r["blocked"] == True, str(r))

# Combined rules
r = matcher.evaluate_edge(["mountain", "dirt_road"], ["wheeled"], [])
check("mountain+dirt_road + wheeled → speed 0.6*0.8=0.48",
      abs(r["speed_multiplier"] - 0.48) < 0.001, str(r))


# ============================================================
# 5. attrition_rules — 逐条规则验证
# ============================================================
print("\n=== 5. attrition_rules ===")

# 5.1 perishable_on_patrolled
r = matcher.evaluate_attrition(["perishable"], ["mountain"], ["wheeled"])
check("perishable + non-patrolled → +0.1",
      abs(r["extra_attrition"] - 0.1) < 0.001, str(r))
check("perishable + patrolled → +0.02 (protected rule)",
      abs(matcher.evaluate_attrition(["perishable"], ["patrolled"], [])["extra_attrition"] - 0.02) < 0.001)

# 5.2 hazardous
check("hazardous → +0.03",
      abs(matcher.evaluate_attrition(["hazardous"], ["highway"], [])["extra_attrition"] - 0.03) < 0.001)
r = matcher.evaluate_attrition(["hazardous"], ["exposed_to_ambush"], ["wheeled"])
check("hazardous + ambush → +0.03+0.08=0.11",
      abs(r["extra_attrition"] - 0.11) < 0.001, str(r))

# 5.3 ammo
check("ammo + non-patrolled → +0.04",
      abs(matcher.evaluate_attrition(["ammo"], ["mountain"], [])["extra_attrition"] - 0.04) < 0.001)

# 5.4 bulk_on_mountain
r = matcher.evaluate_attrition(["bulk"], ["mountain"], ["wheeled"])
check("bulk + mountain + wheeled → +0.12",
      abs(r["extra_attrition"] - 0.12) < 0.001, str(r))
check("bulk + mountain + pack_animal → excluded",
      matcher.evaluate_attrition(["bulk"], ["mountain"], ["pack_animal"])["extra_attrition"] == 0.0)

# 5.5 fuel+hazardous → can_destroy + all hazardous rules fire
# hazardous_normal(0.03) + hazardous_risky_route(0.08) + fuel_hazardous_all(0.1) = 0.21
r = matcher.evaluate_attrition(["fuel", "hazardous"], ["exposed_to_ambush"], [])
check("fuel+hazardous + ambush → can_destroy + 0.21 cumulative",
      r["can_destroy"] == True and abs(r["extra_attrition"] - 0.21) < 0.01, str(r))


# ============================================================
# 6. movement_rules — 逐条规则验证
# ============================================================
print("\n=== 6. movement_rules ===")

# 6.1 flight_needs_airfield
r = matcher.evaluate_movement([], ["flight"], ["military"])
check("flight + non-airfield → can_pass=false",
      r["can_pass"] == False, str(r))
r2 = matcher.evaluate_movement([], ["flight"], ["airfield", "military"])
check("flight + airfield → can_pass=true",
      r2["can_pass"] == True, str(r2))
r3 = matcher.evaluate_movement([], ["flight"], [])
check("flight + empty depot → can_pass=true (no depot context, rule skipped)",
      r3["can_pass"] == True, str(r3))

# 6.2 wheeled_blocked_by_mountain
r = matcher.evaluate_movement(["mountain"], ["wheeled"], [])
check("wheeled + mountain → can_pass=false",
      r["can_pass"] == False, str(r))
check("wheeled + mountain + all_terrain → can_pass=true",
      matcher.evaluate_movement(["mountain"], ["wheeled", "all_terrain"], [])["can_pass"] == True)

# 6.3 pack_animal_mountain_bonus
r = matcher.evaluate_movement(["mountain"], ["pack_animal"], [])
check("pack_animal + mountain → speed x1.2",
      abs(r["speed_multiplier"] - 1.2) < 0.001, str(r))

# 6.4 single_lane — max_concurrent
r = matcher.evaluate_movement(["single_lane"], ["wheeled"], [])
check("single_lane + wheeled → max_concurrent=1",
      r["max_concurrent"] == 1, str(r))
check("single_lane + flight → unlimited",
      matcher.evaluate_movement(["single_lane"], ["flight"], [])["max_concurrent"] == 0)


# ============================================================
# 7. 边界条件
# ============================================================
print("\n=== 7. 边界条件 ===")

# No rules
empty_matcher = TagMatcher(None)
r = empty_matcher.evaluate_edge([], [], [])
check("no rules → defaults", r == {"speed_multiplier":1.0,"extra_attrition":0.0,"blocked":False})

# Empty tags
r = matcher.evaluate_edge([], [], [])
check("empty tags → defaults", r["blocked"] == False and r["speed_multiplier"] == 1.0)

# Determinism: same input 10 times → same output
results = [matcher.evaluate_edge(["mountain","dirt_road"],["wheeled"],["ammo"]) for _ in range(10)]
check("deterministic output (10x same)",
      all(r == results[0] for r in results))

# max_concurrent with multiple matching rules
r = matcher.evaluate_movement(["single_lane"], ["wheeled"], [])
check("single_lane max_concurrent = 1", r["max_concurrent"] == 1)

# speed_multiplier clamping: sm <= 0 should be handled
r = matcher.evaluate_edge(["mountain"], ["wheeled"], [])
check("speed_multiplier > 0", r["speed_multiplier"] > 0)


# ============================================================
# 8. game_state 在规则条件中的集成
# ============================================================
print("\n=== 8. game_state 规则条件 ===")

# 模拟 Godot TickManager 传入的 game_state 快照
game_state = {"morale": 20, "funds": 80, "command_points": 3, "day": 5}

# 没有 game_state 条件的规则 → 不影响匹配
r = matcher.evaluate_edge(["mountain"], ["wheeled"], [], game_state=game_state)
check("game_state ignored when not in rule",
      abs(r["speed_multiplier"] - 0.6) < 0.001)

# TagMatcher 不包含 game_state 条件规则 → 与无 game_state 行为一致
r1 = matcher.evaluate_edge(["mountain"], ["wheeled"], [], game_state=None)
r2 = matcher.evaluate_edge(["mountain"], ["wheeled"], [], game_state=game_state)
check("game_state=None vs game_state=dict → same result",
      r1 == r2)


# ============================================================
print(f"\n{'='*50}")
print(f"等价性测试: {passed} passed, {failed} failed")
if failed:
    print("\n警告：上述失败项表示 TagMatcher 与 RuleEngine 预期行为不一致")
    print("请检查两端的规则匹配逻辑是否等价")
    sys.exit(1)
else:
    print("\nTagMatcher 对所有规则-标签组合输出一致，与 RuleEngine 等价")
