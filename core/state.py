"""
============================================================
办公自动化智能 Agent - 状态定义
============================================================
定义 Agent 在图执行中传递的状态结构。
"""

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    """Agent 状态。

    Attributes:
        messages: 对话消息列表，使用 add_messages reducer 自动合并。
    """

    messages: Annotated[list[BaseMessage], add_messages]
