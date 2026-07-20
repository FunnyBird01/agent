"""
============================================================
办公自动化智能 Agent - Streamlit 聊天界面
============================================================
基于 Streamlit 的 Web 聊天界面，支持多轮对话和中间步骤可视化。

启动方式:
    streamlit run ui/streamlit_app.py
    或: python main.py --ui
"""

import streamlit as st
from datetime import datetime

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage

from config import validate_config, get_config_summary, WORKSPACE_DIR
from core.agent import create_agent
from models.llm import get_llm, test_connection
from tools import get_all_tools
from utils.logger import get_logger

logger = get_logger(__name__)

# --- 页面配置 ---
st.set_page_config(
    page_title="办公自动化智能 Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --- 样式 ---
st.markdown("""
<style>
    .tool-call-box {
        background: #f0f2f6;
        border-left: 4px solid #4a90d9;
        padding: 10px 15px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 0.9em;
    }
    .tool-call-box .tool-name {
        font-weight: bold;
        color: #4a90d9;
    }
    .tool-result-box {
        background: #f8f9fa;
        border-left: 4px solid #28a745;
        padding: 10px 15px;
        border-radius: 4px;
        margin: 8px 0;
        font-size: 0.85em;
        max-height: 200px;
        overflow-y: auto;
    }
    .error-box {
        background: #fff3f3;
        border-left: 4px solid #dc3545;
        padding: 10px 15px;
        border-radius: 4px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)


# --- 初始化 Session State ---

def init_session():
    """初始化 Streamlit session state。"""
    defaults = {
        "messages": [],            # 聊天历史
        "agent": None,             # Agent 实例
        "llm_ok": None,            # LLM 连接状态
        "thread_id": f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "tool_stats": {},          # 工具调用统计
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# --- 侧边栏 ---

def render_sidebar():
    """渲染侧边栏：配置信息和工具列表。"""
    with st.sidebar:
        st.title("🤖 办公智能 Agent")
        st.markdown("基于 **LangGraph + ReAct** 的多步推理智能体")
        st.divider()

        # 配置状态
        st.subheader("⚙️ 系统状态")

        config = get_config_summary()
        if st.session_state.llm_ok is None:
            st.session_state.llm_ok = test_connection()

        if st.session_state.llm_ok:
            st.success(f"✅ LLM 已连接: `{config['model']}`")
        else:
            st.error("❌ LLM 连接失败")
            st.info("请在 `.env` 中配置 `DEEPSEEK_API_KEY`")

        st.info(f"📂 工作区: `{WORKSPACE_DIR}`")

        # 工具列表
        st.divider()
        st.subheader("🔧 可用工具")
        tools = get_all_tools()
        for t in tools:
            desc = t.description.split("\n")[0] if t.description else "无描述"
            with st.expander(f"**{t.name}**"):
                st.caption(t.description[:300] if t.description else "无详细描述")

        # 调用统计
        if st.session_state.tool_stats:
            st.divider()
            st.subheader("📊 工具调用统计")
            for name, count in st.session_state.tool_stats.items():
                st.metric(name, count)

        # 清空对话
        st.divider()
        if st.button("🗑️ 清空对话", use_container_width=True):
            st.session_state.messages = []
            st.session_state.tool_stats = {}
            st.rerun()

        # 工作区文件
        st.divider()
        st.subheader("📁 工作区文件")
        if WORKSPACE_DIR.exists():
            files = list(WORKSPACE_DIR.glob("*"))
            if files:
                for f in sorted(files):
                    st.text(f"• {f.name}")
            else:
                st.caption("（空）")

        st.divider()
        st.caption(f"Thread: `{st.session_state.thread_id}`")


# --- 消息渲染 ---

def render_message(msg, idx: int):
    """渲染单条消息。

    Args:
        msg: LangChain 消息对象
        idx: 消息索引
    """
    role = "user" if isinstance(msg, HumanMessage) else "assistant"

    with st.chat_message(role):
        if isinstance(msg, HumanMessage):
            st.markdown(msg.content)

        elif isinstance(msg, AIMessage):
            # 显示文本内容
            if msg.content:
                st.markdown(msg.content)

            # 显示工具调用
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_name = tc.get("name", "unknown")
                    tool_args = tc.get("args", {})

                    # 更新统计
                    st.session_state.tool_stats[tool_name] = (
                        st.session_state.tool_stats.get(tool_name, 0) + 1
                    )

                    with st.container():
                        st.markdown(f"""
                        <div class="tool-call-box">
                            <span class="tool-name">🔧 调用工具: {tool_name}</span><br>
                            <span>参数: <code>{str(tool_args)[:200]}</code></span>
                        </div>
                        """, unsafe_allow_html=True)

        elif isinstance(msg, ToolMessage):
            content_preview = str(msg.content)[:500]
            if len(str(msg.content)) > 500:
                content_preview += "..."
            st.markdown(f"""
            <div class="tool-result-box">
                <strong>📋 工具返回 ({msg.name}):</strong><br>
                <pre>{content_preview}</pre>
            </div>
            """, unsafe_allow_html=True)


# --- 主界面 ---

def main():
    """Streamlit 应用主函数。"""
    init_session()
    render_sidebar()

    # 标题区
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("💼 办公自动化智能 Agent")
        st.caption("输入你的办公任务，AI 将自动规划并执行多步骤操作")
    with col2:
        if st.button("🔄 重新连接 LLM", use_container_width=True):
            st.session_state.llm_ok = test_connection()
            st.session_state.agent = None
            st.rerun()

    st.divider()

    # 渲染历史消息
    for i, msg in enumerate(st.session_state.messages):
        render_message(msg, i)

    # 输入区
    if prompt := st.chat_input("请输入您的办公任务，例如：帮我搜索最新 AI 新闻并整理成周报..."):

        # 添加用户消息
        st.session_state.messages.append(HumanMessage(content=prompt))

        with st.chat_message("user"):
            st.markdown(prompt)

        # 调用 Agent
        with st.chat_message("assistant"):
            try:
                # 懒加载 Agent
                if st.session_state.agent is None:
                    with st.spinner("⏳ 正在初始化 Agent..."):
                        st.session_state.agent = create_agent()

                agent = st.session_state.agent
                config = {"configurable": {"thread_id": st.session_state.thread_id}}

                # 收集完整结果
                all_messages = []
                seen_message_ids = set()  # 记录已渲染的消息 ID

                # 使用 stream 展示中间步骤
                status_container = st.empty()

                for event in agent.stream(
                    {"messages": [HumanMessage(content=prompt)]},
                    config=config,
                    stream_mode="values",
                ):
                    msgs = event.get("messages", [])
                    if not msgs:
                        continue

                    # 只处理新增的消息
                    new_msgs = [m for m in msgs if id(m) not in seen_message_ids]
                    for msg in new_msgs:
                        seen_message_ids.add(id(msg))
                        all_messages.append(msg)

                        # 如果是 AI 消息且有工具调用，显示状态
                        if isinstance(msg, AIMessage) and msg.tool_calls:
                            with status_container.container():
                                for tc in msg.tool_calls:
                                    tool_name = tc.get("name", "unknown")
                                    st.info(f"🔧 正在调用工具: **{tool_name}**...")

                # 渲染完整对话
                if status_container:
                    status_container.empty()

                # 将新消息加入历史（避免重复）
                existing_ids = {id(m) for m in st.session_state.messages}
                for msg in all_messages:
                    if id(msg) not in existing_ids:
                        st.session_state.messages.append(msg)
                        render_message(msg, len(st.session_state.messages) - 1)

            except ValueError as e:
                st.markdown(f"""
                <div class="error-box">
                    <strong>❌ 配置错误</strong><br>
                    {str(e)}
                </div>
                """, unsafe_allow_html=True)
                st.session_state.messages.append(
                    AIMessage(content=f"❌ 配置错误: {str(e)}")
                )

            except Exception as e:
                logger.error(f"Agent 执行失败: {e}", exc_info=True)
                st.markdown(f"""
                <div class="error-box">
                    <strong>❌ 执行出错</strong><br>
                    {str(e)}
                </div>
                """, unsafe_allow_html=True)
                st.session_state.messages.append(
                    AIMessage(content=f"❌ 执行出错: {str(e)}")
                )


if __name__ == "__main__":
    main()
