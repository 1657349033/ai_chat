"""
Widget 推送工具 — 供 LangChain/LangGraph Agent 调用

用法:
    from backend.app.ai.agents.tools.widget_tool import widget_tool
    tools = [widget_tool, ...]
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from backend.app.ai.output.widget import make_widget_event


WIDGET_TYPE_DESC = """Widget type.
"""


class WidgetInput(BaseModel):
    type: str = Field(description=WIDGET_TYPE_DESC)
    data: Any = Field(
        description="Widget data payload. Schema is defined by the triggering skill, not this tool."
    )

@tool("widget_tool", args_schema=WidgetInput)
def widget_tool(type: str, data: Any, config: RunnableConfig) -> dict:
    """
        可以向前端推送各种组件。本工具只有在技能中或者提示中明确说明才可以调用
    """
    # writer = get_stream_writer()
    # writer(make_widget_event(type, data))
    # return "ok"

    return make_widget_event(type, data)



def make_search_from_search(results: Any) -> dict:
    if isinstance(results, str):
        try:
            results = json.loads(results)
        except (json.JSONDecodeError, TypeError):
            return None
    if not isinstance(results, list):
        return None
    search = [
        {
            "title": r.get("title", ""),
            "url": r.get("url") or r.get("link", ""),
            "content": r.get("content") or r.get("snippet", ""),
        }
        for r in results
        if r.get("title") or r.get("url") or r.get("link")
    ]
    if not search:
        return None
    return make_widget_event("search", search)