"""
标签匹配引擎 — Python 等价实现 RuleEngine.gd

所有规则定义在 data/rules/*.json 中（Godot 侧），此模块是解释器。
与 Godot 端保持逻辑等价，确保"预判 = 结算"。

用法:
    from .tag_matcher import TagMatcher
    matcher = TagMatcher(rules)
    result = matcher.evaluate_edge(edge_tags, fleet_tags, item_tags)
    # → {"speed_multiplier": 0.6, "extra_attrition": 0.05, "blocked": False}
"""

from typing import List, Dict, Optional, Any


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
                         item_tags: List[str]) -> bool:
        """通用条件匹配（用于 edge_modifiers 和 attrition_rules）

        所有指定字段必须同时满足（AND 逻辑），与 RuleEngine._match_condition() 等价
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
        return True

    @staticmethod
    def _match_condition_depot(cond: Dict, edge_tags: List[str], fleet_tags: List[str],
                               depot_tags: List[str]) -> bool:
        """条件匹配（含 depot_tags，用于 movement_rules）

        与 RuleEngine._match_condition_depot() 等价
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
        if cond.get("depot_tags_exclude") and _has_any(depot_tags, cond["depot_tags_exclude"]):
            return False
        return True

    # ==================== 规则评估 ====================

    def evaluate_edge(self, edge_tags: List[str], fleet_tags: List[str],
                      item_tags: Optional[List[str]] = None) -> Dict[str, Any]:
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
            if self._match_condition(cond, edge_tags, fleet_tags, item_tags):
                effect = rule.get("effect", {})
                if "speed_multiplier" in effect:
                    result["speed_multiplier"] *= effect["speed_multiplier"]
                if "extra_attrition" in effect:
                    result["extra_attrition"] += effect["extra_attrition"]
                if "blocked" in effect:
                    result["blocked"] = result["blocked"] or effect["blocked"]

        return result

    def evaluate_attrition(self, item_tags: List[str], edge_tags: List[str],
                           fleet_tags: Optional[List[str]] = None) -> Dict[str, Any]:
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
            if self._match_condition(cond, edge_tags, fleet_tags, item_tags):
                effect = rule.get("effect", {})
                if "extra_attrition" in effect:
                    result["extra_attrition"] += effect["extra_attrition"]
                if "can_destroy" in effect:
                    result["can_destroy"] = result["can_destroy"] or effect["can_destroy"]

        return result

    def evaluate_movement(self, edge_tags: List[str], fleet_tags: List[str],
                          depot_tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """检查运力能否通过指定路线。

        等价于 RuleEngine.evaluate_movement()
        返回: {can_pass: bool, speed_multiplier: float, max_concurrent: int}
        """
        if depot_tags is None:
            depot_tags = []

        result = {
            "can_pass": True,
            "speed_multiplier": 1.0,
            "max_concurrent": 0,  # 0 = unlimited
        }

        for rule in self._movement_rules:
            cond = rule.get("condition", {})
            if self._match_condition_depot(cond, edge_tags, fleet_tags, depot_tags):
                effect = rule.get("effect", {})
                if "can_pass" in effect:
                    result["can_pass"] = result["can_pass"] and effect["can_pass"]
                if "can_land" in effect and "flight" in fleet_tags:
                    result["can_pass"] = result["can_pass"] and effect["can_land"]
                if "speed_multiplier" in effect:
                    result["speed_multiplier"] *= effect["speed_multiplier"]
                if "max_concurrent" in effect:
                    result["max_concurrent"] = max(result["max_concurrent"],
                                                   effect["max_concurrent"])

        return result

    @property
    def has_rules(self) -> bool:
        """是否有已加载的规则"""
        return bool(self._edge_modifiers or self._attrition_rules or self._movement_rules)
