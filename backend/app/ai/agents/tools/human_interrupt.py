
"""
统一 Interrupt 工具
所有技能共用此工具，前端根据 widget_type 渲染不同 UI。

widget_type 枚举：
  - select       : 单选按钮组
  - confirm      : 二次确认（是/否）
  - input        : 自由文本输入
  - multi_select : 多选按钮组
"""
import json
from typing import Optional, Any
from langchain_core.tools import tool
from langgraph.types import interrupt
from pydantic import BaseModel, Field
class HumanInterruptInput(BaseModel):
    title: str = Field(description="弹窗标题")
    widget_type: str = Field(description="UI类型：select / confirm / input / multi_select")
    message: str = Field(description="提示信息")
    options: Any = Field(default=None, description="select 或 multi_select 时的选项列表")
    placeholder: Optional[str] = Field(default=None, description="input 时的占位符")
    extra: Any = Field(default=None, description="业务扩展字段")

@tool(args_schema=HumanInterruptInput)
def human_interrupt(
        title: str,
        widget_type: str,
        message: str,
        options: Any = None,
        placeholder: Optional[str] = None,
        extra: Any = None
) -> str:
    """
    通用人机交互工具，当需要用户选择、确认或输入信息时调用。

    参数说明：
      - title: 弹窗标题
      - type: UI类型，可选 select / confirm / input / multi_select
      - message: 提示信息
      - options: select 或 multi_select 时的选项列表
      - placeholder: input 时的占位符文本
      - extra: 业务自定义扩展字段
    """
    if isinstance(options, str):
        try:
            options = json.loads(options)
        except json.JSONDecodeError:
            options = [o.strip() for o in options.split(",")]

    if isinstance(extra, str):
        try:
            extra = json.loads(extra)
        except json.JSONDecodeError:
            pass
    payload = {
        "type": widget_type,
        "title": title,
        "message": message,
    }
    if options is not None:
        payload["options"] = options
    if placeholder is not None:
        payload["placeholder"] = placeholder
    if extra:
        payload["extra"] = extra
    answer = interrupt(payload)
    return f"用户回复：{answer}"