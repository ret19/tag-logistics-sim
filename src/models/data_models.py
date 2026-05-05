from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class MetaData(BaseModel):
    """元数据模型"""
    sim_id: str = Field(..., description="外部传入的唯一标识，用于日志追踪")
    timestamp: Optional[datetime] = Field(None, description="可选的时间戳")


class Node(BaseModel):
    """节点模型"""
    id: str = Field(..., description="节点唯一标识")
    name: str = Field(..., description="节点名称")
    type: str = Field(..., description="节点类型: hub|outpost|village")
    capacity: float = Field(..., description="节点容量")
    tags: List[str] = Field(default_factory=list, description="节点标签")


class Edge(BaseModel):
    """边模型"""
    id: str = Field(..., description="边唯一标识")
    from_node: str = Field(..., alias="from", description="起点节点ID")
    to_node: str = Field(..., alias="to", description="终点节点ID")
    distance: float = Field(..., description="距离(km)")
    condition: float = Field(..., ge=0.0, le=1.0, description="道路状况(0-1)")
    danger_level: float = Field(0.0, ge=0.0, le=1.0, description="危险等级(0-1)")
    blocked: bool = Field(False, description="是否阻断")
    one_way: bool = Field(False, description="是否单向通行")
    tags: List[str] = Field(default_factory=list, description="路线标签")
    
    model_config = ConfigDict(populate_by_name=True)


class Network(BaseModel):
    """网络模型"""
    nodes: List[Node] = Field(..., description="节点列表")
    edges: List[Edge] = Field(..., description="边列表")


class FleetTemplate(BaseModel):
    """运力模板模型"""
    speed: float = Field(..., gt=0, description="速度(km/h)")
    capacity: float = Field(..., gt=0, description="载重容量")
    fuel_consume: float = Field(..., ge=0, description="油耗(每公里)")
    tags: List[str] = Field(default_factory=list, description="运力标签")


class Task(BaseModel):
    """任务模型"""
    id: str = Field(..., description="任务唯一标识")
    type: str = Field(..., description="任务类型: supply|equipment")
    item: str = Field(..., description="物资类型")
    quantity: float = Field(..., gt=0, description="数量")
    origin: str = Field(..., description="起点节点ID")
    destination: str = Field(..., description="终点节点ID")
    priority: int = Field(1, description="优先级，数值大者优先")
    assigned_fleet: Optional[str] = Field(None, description="指定运力模板")
    assigned_specific_fleet_id: Optional[str] = Field(None, description="指定具体运力实例ID")
    route_override: Optional[List[str]] = Field(None, description="手动指定路径")
    deadline: Optional[float] = Field(None, description="截止时间(小时)")
    
    model_config = ConfigDict(extra="ignore")


class GlobalModifiers(BaseModel):
    """全局修正因子"""
    weather_factor: float = Field(1.0, gt=0, description="天气因素（影响行驶速度）")
    attrition_base: float = Field(0.02, ge=0, description="基础损耗率（每百公里）")
    attrition_limit: float = Field(0.3, ge=0, le=1.0, description="单边损耗率上限")
    attrition_condition_weight: float = Field(0.5, ge=0, le=1.0,
                                              description="道路状况对损耗的权重")
    load_time_hours: float = Field(1.0, ge=0, description="装载时间（小时）")
    unload_time_hours: float = Field(1.0, ge=0, description="卸载时间（小时）")

    model_config = ConfigDict(extra="ignore")


class RuleEffect(BaseModel):
    """规则效果"""
    speed_multiplier: float = Field(1.0, description="速度修正系数")
    extra_attrition: float = Field(0.0, description="额外损耗")
    blocked: bool = Field(False, description="是否阻断")
    can_pass: Optional[bool] = Field(None, description="是否可通行")
    can_land: Optional[bool] = Field(None, description="是否可降落")
    can_destroy: bool = Field(False, description="是否可摧毁")
    max_concurrent: int = Field(0, description="最大并行数 (0=无限)")

    model_config = ConfigDict(extra="allow")


class RuleCondition(BaseModel):
    """规则条件 — 所有字段可选，AND 逻辑"""
    edge_tags: Optional[List[str]] = Field(None, description="路线必须包含所有指定标签")
    edge_tags_any: Optional[List[str]] = Field(None, description="路线包含任一标签")
    edge_tags_exclude: Optional[List[str]] = Field(None, description="路线不得包含任一标签")
    fleet_tags: Optional[List[str]] = Field(None, description="运力必须包含所有指定标签")
    fleet_tags_any: Optional[List[str]] = Field(None, description="运力包含任一标签")
    fleet_tags_exclude: Optional[List[str]] = Field(None, description="运力不得包含任一标签")
    item_tags: Optional[List[str]] = Field(None, description="物资必须包含所有指定标签")
    item_tags_any: Optional[List[str]] = Field(None, description="物资包含任一标签")
    item_tags_exclude: Optional[List[str]] = Field(None, description="物资不得包含任一标签")
    depot_tags: Optional[List[str]] = Field(None, description="据点必须包含所有指定标签")
    depot_tags_exclude: Optional[List[str]] = Field(None, description="据点不得包含任一标签")

    model_config = ConfigDict(extra="allow")


class Rule(BaseModel):
    """单条规则"""
    id: str = Field(..., description="规则唯一标识")
    condition: RuleCondition = Field(default_factory=RuleCondition)
    effect: RuleEffect = Field(default_factory=RuleEffect)

    model_config = ConfigDict(extra="allow")


class RulesData(BaseModel):
    """规则数据容器 — 来自 data/rules/*.json"""
    edge_modifiers: List[Rule] = Field(default_factory=list, description="路况修正规则")
    attrition_rules: List[Rule] = Field(default_factory=list, description="损耗规则")
    movement_rules: List[Rule] = Field(default_factory=list, description="通行规则")

    model_config = ConfigDict(extra="allow")


class InputData(BaseModel):
    """输入数据模型"""
    meta: MetaData = Field(default_factory=lambda: MetaData(sim_id="default"))
    network: Network = Field(...)
    inventory: Dict[str, Dict[str, Dict[str, float]]] = Field(...)
    fleet_templates: Dict[str, FleetTemplate] = Field(...)
    tasks: List[Task] = Field(...)
    global_modifiers: GlobalModifiers = Field(default_factory=GlobalModifiers)
    rules: Optional[RulesData] = Field(None, description="标签驱动规则 (来自 Godot RuleEngine)")
    item_tags: Dict[str, List[str]] = Field(default_factory=dict, description="物资名 → 标签列表")
    game_state: Dict[str, float] = Field(default_factory=dict, description="Godot GameState 数值快照 (morale/funds/command_points/day/flag:xxx)")

    model_config = ConfigDict(extra="allow")  # 遵守无关数据容忍原则
