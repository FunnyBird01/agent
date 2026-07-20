"""
============================================================
办公自动化智能 Agent - LangGraph ReAct 推理核心
============================================================
基于 LangGraph 构建 ReAct（Reasoning + Acting）推理循环：
  Agent 节点 → 判断是否调用工具 → 工具节点 → Agent 节点 → ... → 结束

核心流程:
  User Input → [Agent: 分析+决策] → 需要工具? → [Tools: 执行]
                    ↑                                    │
                    └────────────────────────────────────┘
                    (循环直到 Agent 给出最终回答)
"""

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

from .state import AgentState
from .prompts import SYSTEM_PROMPT
from models.llm import get_llm
from tools import get_all_tools
from utils.logger import get_logger

logger = get_logger(__name__)


def create_agent():
    """创建配置好的 LangGraph ReAct Agent。

    构建步骤:
    1. 初始化 LLM（DeepSeek，带 Function Calling）
    2. 加载所有工具
    3. 绑定工具到 LLM
    4. 构建 StateGraph（Agent 节点 + Tool 节点）
    5. 添加条件路由（是否需要工具?）
    6. 编译并返回可执行的 Agent

    Returns:
        编译好的 LangGraph Runnable（可调用 .invoke() / .stream()）
    """
    logger.info("=" * 50)
    logger.info("构建 ReAct Agent...")

    # 1. 初始化 LLM
    llm = get_llm()

    # 2. 加载工具
    tools = get_all_tools()
    logger.info(f"已加载 {len(tools)} 个工具: {[t.name for t in tools]}")

    # 3. 绑定工具到 LLM（启用 Function Calling）
    llm_with_tools = llm.bind_tools(tools)

    # 4. 定义 Agent 节点
    def chatbot_node(state: AgentState) -> dict:
        """Agent 推理节点：调用 LLM 决定下一步行动。

        如果 LLM 返回 tool_calls，LangGraph 会自动路由到工具节点；
        否则路由到 END，对话结束。
        """
        messages = state["messages"]

        # 确保系统提示词在最前面
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)

        logger.info(f"🧠 Agent 推理中... (当前消息数: {len(messages)})")
        response = llm_with_tools.invoke(messages)

        # 记录是否调用了工具
        if hasattr(response, "tool_calls") and response.tool_calls:
            tool_names = [tc.get("name", "unknown") for tc in response.tool_calls]
            logger.info(f"🔧 Agent 决定调用工具: {tool_names}")

        return {"messages": [response]}

    # 5. 定义工具节点
    tool_node = ToolNode(tools=tools)

    # 6. 构建图
    graph_builder = StateGraph(AgentState)

    graph_builder.add_node("chatbot", chatbot_node)
    graph_builder.add_node("tools", tool_node)

    # 入口
    graph_builder.set_entry_point("chatbot")

    # 条件路由: tools_condition 自动检查最后一条消息是否有 tool_calls
    graph_builder.add_conditional_edges(
        "chatbot",
        tools_condition,
        {
            "tools": "tools",   # 有 tool_calls → 执行工具
            END: END,           # 无 tool_calls → 结束
        },
    )

    # 工具执行后回到 Agent 继续推理
    graph_builder.add_edge("tools", "chatbot")

    # 7. 编译（带内存检查点，支持多轮对话）
    memory = MemorySaver()
    agent = graph_builder.compile(checkpointer=memory)

    logger.info("✅ ReAct Agent 构建完成!")
    logger.info("=" * 50)

    return agent


def run_agent(
    user_message: str,
    thread_id: str = "default",
) -> str:
    """运行 Agent 处理用户任务（简化接口）。

    Args:
        user_message: 用户的任务描述或问题
        thread_id: 对话线程 ID，用于多轮对话记忆

    Returns:
        Agent 的最终回答文本
    """
    agent = create_agent()
    config = {"configurable": {"thread_id": thread_id}}

    logger.info(f"📨 收到任务 (thread={thread_id}): {user_message[:100]}...")

    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=user_message)]},
            config=config,
        )

        # 提取最后一条 AI 消息
        messages = result.get("messages", [])
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content:
                return msg.content

        return "[Agent 未生成回答]"

    except Exception as e:
        logger.error(f"Agent 执行失败: {e}")
        return f"❌ 任务执行失败: {str(e)}\n\n请检查:\n1. DeepSeek API Key 是否正确\n2. 网络连接是否正常\n3. 任务描述是否清晰"


def run_agent_stream(
    user_message: str,
    thread_id: str = "default",
):
    """流式运行 Agent，逐步返回中间结果。

    每次 yield 一个事件字典:
    - {"type": "thinking", "content": "..."}    - Agent 正在思考
    - {"type": "tool_call", "name": "...", "args": {...}}  - 调用工具
    - {"type": "tool_result", "content": "..."} - 工具返回结果
    - {"type": "message", "content": "..."}     - Agent 消息
    - {"type": "done"}                           - 完成
    - {"type": "error", "content": "..."}        - 错误

    Args:
        user_message: 用户任务描述
        thread_id: 对话线程 ID

    Yields:
        dict: 事件字典
    """
    agent = create_agent()
    config = {"configurable": {"thread_id": thread_id}}

    logger.info(f"📨 流式任务 (thread={thread_id}): {user_message[:100]}...")

    try:
        for event in agent.stream(
            {"messages": [HumanMessage(content=user_message)]},
            config=config,
            stream_mode="values",
        ):
            messages = event.get("messages", [])
            if not messages:
                continue

            last_msg = messages[-1]

            if isinstance(last_msg, AIMessage):
                if last_msg.tool_calls:
                    for tc in last_msg.tool_calls:
                        yield {
                            "type": "tool_call",
                            "name": tc.get("name", "unknown"),
                            "args": tc.get("args", {}),
                        }
                if last_msg.content:
                    yield {"type": "message", "content": last_msg.content}

            elif isinstance(last_msg, ToolMessage):
                yield {
                    "type": "tool_result",
                    "name": last_msg.name,
                    "content": last_msg.content[:500] + ("..." if len(str(last_msg.content)) > 500 else ""),
                }

        yield {"type": "done"}

    except Exception as e:
        logger.error(f"流式执行失败: {e}")
        yield {"type": "error", "content": str(e)}
