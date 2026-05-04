from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime


class LossDetail(BaseModel):
    """损耗详情"""
    attrition: float = Field(0.0, description="损耗数量")
    cause: List[str] = Field(default_factory=list, description="损耗原因")


class TaskResult(BaseModel):
    """任务结果"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="任务状态: completed|pending|failed")
    arrived_quantity: float = Field(0.0, description="到达数量")
    time_taken: float = Field(0.0, description="耗时(小时)")
    route: List[str] = Field(default_factory=list, description="实际路径")
    fleet_instance_used: Optional[str] = Field(None, description="使用的运力实例ID")
    loss_details: Optional[LossDetail] = Field(None, description="损耗详情")


class FleetStatus(BaseModel):
    """运力状态"""
    template: str = Field(..., description="运力模板名称")
    location: str = Field(..., description="当前位置")
    state: str = Field(..., description="运力状态")
    eta: float = Field(0.0, description="预计到达时间")
    fuel_remaining: float = Field(100.0, description="剩余燃料百分比")


class LogEntry(BaseModel):
    """日志条目"""
    level: str = Field(..., description="日志级别: INFO|WARN|ERROR")
    msg: str = Field(..., description="日志消息")


class OutputData(BaseModel):
    """输出数据模型"""
    meta: Dict[str, Any] = Field(default_factory=dict)
    task_results: List[TaskResult] = Field(default_factory=list)
    updated_inventory: Dict[str, Dict[str, Dict[str, float]]] = Field(default_factory=dict)
    fleet_status: Dict[str, FleetStatus] = Field(default_factory=dict)
    pending_tasks: List[Dict[str, Any]] = Field(default_factory=list)
    logs: List[LogEntry] = Field(default_factory=list)
    
    def add_log(self, level: str, message: str):
        """添加日志"""
        self.logs.append(LogEntry(level=level, msg=message))
    
    def add_task_result(self, task_result: TaskResult):
        """添加任务结果"""
        self.task_results.append(task_result)
