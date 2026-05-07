"""
标签匹配引擎 — Python 等价实现 RuleEngine.gd

所有规则定义在 data/rules/*.json 中（Godot 侧），此模块是解释器。
与 Godot 端保持逻辑等价，确保"预判 = 结算"。

用法:
    from .tag_matcher import TagMatcher
    matcher = TagMatcher(rules)
    result = matcher.evaluate_edge(edge_tags, fleet_tags, item_tags)
    # → {"speed_multiplier": 0.6, "extra_attrition": 0.05, "blocked": False}

规则 condition 支持可选的 game_state 字段（字符串表达式）：
    "game_state": "morale < 30"  或  "funds >= 100 and command_points > 0"
"""

from typing import List, Dict, Optional, Any
import re


def _has_all(tags: List[str], required: List[str]) -> bool:
    """所有 required 标签都在 tags 中（AND）"""
    for tag in required:
        if tag not in tags:
            return False
    return True


def _has_any(tags: List[str], candidates: List[str]) -> bool:
    """至少一个 candidates 标签在 tags 中（OR）"""
    for tag in candidates:
        if tag in tags:
            return True
    return len(candidates) == 0


# ── game_state 表达式求值 ──

_OPS = [(">=", lambda a, b: a >= b),
        ("<=", lambda a, b: a <= b),
        ("!=", lambda a, b: a != b),
        ("==", lambda a, b: a == b),
        (">",  lambda a, b: a > b),
        ("<",  lambda a, b: a < b)]


def _eval_game_state_condition(expr: str, game_state: Dict[str, float]) -> bool:
    """简单表达式求值器 — 等价于 Godot ConditionEvaluator 的子集。

    支持: and / or / not / 括号 / 比较运算符
    变量名直接映射 game_state dict 的键。
    空字符串视为 true。
    """
    expr = expr.strip()
    if not expr:
        return True

    try:
        tokens = _tokenize(expr)
        evaluator = _GSCEvaluator(tokens, game_state)
        return evaluator.parse_or()
    except Exception:
        return False  # 解析失败时拒绝（保守策略，对齐 Godot ConditionEvaluator）


def _tokenize(s: str) -> List[str]:
    """词法分析"""
    tokens = []
    s = s.lower().strip()
    i = 0
    while i < len(s):
        c = s[i]
        if c in (' ', '\t'):
            i += 1
            continue
        if c in ('(', ')'):
            tokens.append(c)
            i += 1
            continue
        # 双字符运算符
        if i + 1 < len(s) and s[i:i+2] in ('>=', '<=', '!=', '=='):
            tokens.append(s[i:i+2])
            i += 2
            continue
        if c in ('>', '<'):
            tokens.append(c)
            i += 1
            continue
        # 标识符 / 数字 / flag:id
        end = i
        while end < len(s) and s[end] not in (' ', '\t', '(', ')', '>', '<', '=', '!'):
            end += 1
        tokens.append(s[i:end])
        i = end
    return tokens


class _GSCEvaluator:
    """game_state 条件递归下降求值器"""

    def __init__(self, tokens: List[str], game_state: Dict[str, float]):
        self._tokens = tokens
        self._pos = 0
        self._gs = game_state

    def parse_or(self) -> bool:
        left = self.parse_and()
        while self._match("or"):
            right = self.parse_and()
            left = left or right
        return left

    def parse_and(self) -> bool:
        left = self.parse_not()
        while self._match("and"):
            right = self.parse_not()
            left = left and right
        return left

    def parse_not(self) -> bool:
        if self._match("not"):
            return not self.parse_not()
        return self.parse_primary()

    def parse_primary(self) -> bool:
        if self._match("("):
            result = self.parse_or()
            self._match(")")  # 宽松：不强制匹配
            return result
        return self.parse_atom()

    def parse_atom(self) -> bool:
        if self._pos >= len(self._tokens):
            return False

        token = self._tokens[self._pos]

        # flag:xxx → 检查 game_state 中是否有该 flag
        if token.startswith("flag:"):
            self._pos += 1
            flag_id = token[5:]
            # 支持 flag:xxx 或 not flag:xxx
            flag_key = f"flag:{flag_id}"
            return self._gs.get(flag_key, 0.0) > 0.0

        # 变量名 → 比较运算
        if token in self._gs or token in ("morale", "funds", "command_points", "day"):
            var_name = token
            self._pos += 1

            if self._pos >= len(self._tokens):
                return False

            op = self._tokens[self._pos]
            self._pos += 1

            if self._pos >= len(self._tokens):
                return False

            raw = self._tokens[self._pos]
            self._pos += 1

            try:
                value = float(raw)
            except ValueError:
                return False

            actual = self._gs.get(var_name, 0.0)

            if op == ">":  return actual > value
            if op == "<":  return actual < value
            if op == ">=": return actual >= value
            if op == "<=": return actual <= value
            if op == "==": return actual == value
            if op == "!=": return actual != value

            return False

        self._pos += 1
        return False

    def _match(self, token: str) -> bool:
        if self._pos < len(self._tokens) and self._tokens[self._pos] == token:
            self._pos += 1
            return True
        return False


# ── 主类 ──


class TagMatcher:
    """标签驱动规则匹配器 — 等价于 Godot RuleEngine"""

    def __init__(self, rules: Optional[Dict[str, Any]] = None):
        """
        rules: {"edge_modifiers": [...], "attrition_rules": [...], "movement_rules": [...]}
        如果 None 或为空，所有评估返回默认值（无修正）
        """
        self._edge_modifiers: List[Dict] = []
        self._attrition_rules: List[Dict] = []
        self._movement_rules: List[Dict] = []

        if rules:
            self._edge_modifiers = rules.get("edge_modifiers", [])
            self._attrition_rules = rules.get("attrition_rules", [])
            self._movement_rules = rules.get("movement_rules", [])

    # ==================== 条件匹配 ====================

    @staticmethod
    def _match_condition(cond: Dict, edge_tags: List[str], fleet_tags: List[str],
                         item_tags: List[str], game_state: Optional[Dict] = None) -> bool:
        """通用条件匹配（用于 edge_modifiers 和 attrition_rules）

        所有指定字段必须同时满足（AND 逻辑），与 RuleEngine._match_condition() 等价。
        新增：game_state 表达式求值。
        """
        if cond.get("edge_tags") and not _has_all(edge_tags, cond["edge_tags"]):
            return False
        if cond.get("edge_tags_any") and not _has_any(edge_tags, cond["edge_tags_any"]):
            return False
        if cond.get("edge_tags_exclude") and _has_any(edge_tags, cond["edge_tags_exclude"]):
            return False
        if cond.get("fleet_tags") and not _has_all(fleet_tags, cond["fleet_tags"]):
            return False
        if cond.get("fleet_tags_any") and not _has_any(fleet_tags, cond["fleet_tags_any"]):
            return False
        if cond.get("fleet_tags_exclude") and _has_any(fleet_tags, cond["fleet_tags_exclude"]):
            return False
        if cond.get("item_tags") and not _has_all(item_tags, cond["item_tags"]):
            return False
        if cond.get("item_tags_any") and not _has_any(item_tags, cond["item_tags_any"]):
            return False
        if cond.get("item_tags_exclude") and _has_any(item_tags, cond["item_tags_exclude"]):
            return False
        # game_state 表达式
        if cond.get("game_state") and game_state:
            if not _eval_game_state_condition(cond["game_state"], game_state):
                return False
        return True

    @staticmethod
    def _match_condition_depot(cond: Dict, edge_tags: List[str], fleet_tags: List[str],
                               depot_tags: List[str], game_state: Optional[Dict] = None) -> bool:
        """条件匹配（含 depot_tags，用于 movement_rules）

        与 RuleEngine._match_condition_depot() 等价。
        新增：game_state 表达式求值。
        """
        if cond.get("edge_tags") and not _has_all(edge_tags, cond["edge_tags"]):
            return False
        if cond.get("edge_tags_any") and not _has_any(edge_tags, cond["edge_tags_any"]):
            return False
        if cond.get("edge_tags_exclude") and _has_any(edge_tags, cond["edge_tags_exclude"]):
            return False
        if cond.get("fleet_tags") and not _has_all(fleet_tags, cond["fleet_tags"]):
            return False
        if cond.get("fleet_tags_any") and not _has_any(fleet_tags, cond["fleet_tags_any"]):
            return False
        if cond.get("fleet_tags_exclude") and _has_any(fleet_tags, cond["fleet_tags_exclude"]):
            return False
        if cond.get("depot_tags") and not _has_all(depot_tags, cond["depot_tags"]):
            return False
        if cond.get("depot_tags_exclude") and depot_tags and _has_any(depot_tags, cond["depot_tags_exclude"]):
            return False
        # game_state 表达式
        if cond.get("game_state") and game_state:
            if not _eval_game_state_condition(cond["game_state"], game_state):
                return False
        return True

    # ==================== 规则评估 ====================

    def evaluate_edge(self, edge_tags: List[str], fleet_tags: List[str],
                      item_tags: Optional[List[str]] = None,
                      game_state: Optional[Dict] = None) -> Dict[str, Any]:
        """评估一条路线的旅行效果。

        等价于 RuleEngine.evaluate_edge()
        返回: {speed_multiplier: float, extra_attrition: float, blocked: bool}
        """
        if item_tags is None:
            item_tags = []

        result = {
            "speed_multiplier": 1.0,
            "extra_attrition": 0.0,
            "blocked": False,
        }

        for rule in self._edge_modifiers:
            cond = rule.get("condition", {})
            if self._match_condition(cond, edge_tags, fleet_tags, item_tags, game_state):
                effect = rule.get("effect", {})
                if "speed_multiplier" in effect:
                    result["speed_multiplier"] *= effect["speed_multiplier"]
                if "extra_attrition" in effect:
                    result["extra_attrition"] += effect["extra_attrition"]
                if "blocked" in effect:
                    result["blocked"] = result["blocked"] or effect["blocked"]

        return result

    def evaluate_attrition(self, item_tags: List[str], edge_tags: List[str],
                           fleet_tags: Optional[List[str]] = None,
                           game_state: Optional[Dict] = None) -> Dict[str, Any]:
        """评估运输物资的损耗。

        等价于 RuleEngine.evaluate_attrition()
        返回: {extra_attrition: float, can_destroy: bool}
        """
        if fleet_tags is None:
            fleet_tags = []

        result = {
            "extra_attrition": 0.0,
            "can_destroy": False,
        }

        for rule in self._attrition_rules:
            cond = rule.get("condition", {})
            if self._match_condition(cond, edge_tags, fleet_tags, item_tags, game_state):
                effect = rule.get("effect", {})
                if "extra_attrition" in effect:
                    result["extra_attrition"] += effect["extra_attrition"]
                if "can_destroy" in effect:
                    result["can_destroy"] = result["can_destroy"] or effect["can_destroy"]

        return result

    def evaluate_movement(self, edge_tags: List[str], fleet_tags: List[str],
                          depot_tags: Optional[List[str]] = None,
                          game_state: Optional[Dict] = None) -> Dict[str, Any]:
        """检查运力能否通过指定路线。

        等价于 RuleEngine.evaluate_movement()

        depot_tags=None 或不提供 → 仅评估边级规则（can_pass/speed）
        depot_tags 非空 → 同时评估据点级规则（can_land）

        返回: {can_pass: bool, speed_multiplier: float, max_concurrent: int}
        """
        if depot_tags is None:
            depot_tags = []

        has_depot_ctx = len(depot_tags) > 0

        result = {
            "can_pass": True,
            "speed_multiplier": 1.0,
            "max_concurrent": 0,  # 0 = unlimited
        }

        for rule in self._movement_rules:
            cond = rule.get("condition", {})
            # 没有 depot 上下文时，跳过含 depot 条件的规则
            if not has_depot_ctx and (cond.get("depot_tags") or cond.get("depot_tags_exclude")):
                continue
            if self._match_condition_depot(cond, edge_tags, fleet_tags, depot_tags, game_state):
                effect = rule.get("effect", {})
                if "can_pass" in effect:
                    result["can_pass"] = result["can_pass"] and effect["can_pass"]
                if "can_land" in effect and "flight" in fleet_tags:
                    result["can_pass"] = result["can_pass"] and effect["can_land"]
                if "speed_multiplier" in effect:
                    result["speed_multiplier"] *= effect["speed_multiplier"]
                if "max_concurrent" in effect:
                    val = effect["max_concurrent"]
                    if val > 0:
                        if result["max_concurrent"] == 0:
                            result["max_concurrent"] = val
                        else:
                            result["max_concurrent"] = min(result["max_concurrent"], val)

        return result

    @property
    def has_rules(self) -> bool:
        """是否有已加载的规则"""
        return bool(self._edge_modifiers or self._attrition_rules or self._movement_rules)
