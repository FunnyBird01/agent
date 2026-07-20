"""
============================================================
办公自动化智能 Agent - FastAPI 服务端
============================================================
提供 RESTful API 接口，供前端或其他系统调用 Agent 能力。

启动方式:
    python api.py
    或: uvicorn api:app --host 0.0.0.0 --port 8000 --reload

API 端点:
    POST /api/chat          - 发送任务，获取 Agent 回复
    POST /api/chat/stream   - 流式发送任务，SSE 方式返回
    GET  /api/health        - 健康检查
    GET  /api/tools         - 列出可用工具
    GET  /api/config        - 查看配置摘要（隐藏敏感信息）
"""

from contextlib import asynccontextmanager

import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from langchain_core.messages import HumanMessage, AIMessage

from config import API_HOST, API_PORT, validate_config, get_config_summary
from core.agent import create_agent, run_agent_stream
from tools import get_all_tools
from utils.logger import get_logger

logger = get_logger(__name__)

# --- 全局 Agent 实例 ---
_agent = None


def get_agent():
    """获取全局 Agent 实例（懒加载）。"""
    global _agent
    if _agent is None:
        _agent = create_agent()
    return _agent


# --- 请求/响应模型 ---

class ChatRequest(BaseModel):
    """聊天请求。"""
    message: str = Field(..., description="用户任务描述或问题", min_length=1, max_length=10000)
    thread_id: str = Field(default="default", description="对话线程 ID（用于多轮对话）")


class ChatResponse(BaseModel):
    """聊天响应。"""
    response: str = Field(..., description="Agent 的完整回答")
    thread_id: str = Field(default="default", description="对话线程 ID")


class ToolInfo(BaseModel):
    """工具信息。"""
    name: str
    description: str


class HealthResponse(BaseModel):
    """健康检查响应。"""
    status: str
    version: str
    tools_count: int


# --- 应用生命周期 ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭时的处理。"""
    logger.info("🚀 FastAPI 服务启动中...")
    # 启动时验证配置
    if not validate_config():
        logger.warning("配置验证未通过，部分功能可能不可用。")
    # 预热 Agent
    get_agent()
    logger.info(f"✅ 服务已就绪: http://{API_HOST}:{API_PORT}")
    yield
    logger.info("🛑 服务关闭")


# --- 创建 FastAPI 应用 ---

app = FastAPI(
    title="办公自动化智能 Agent",
    description="基于 LangGraph + ReAct 的多步推理办公智能体 API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- API 端点 ---

@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """健康检查。"""
    tools = get_all_tools()
    return HealthResponse(
        status="ok",
        version="1.0.0",
        tools_count=len(tools),
    )


@app.get("/api/config")
async def get_config():
    """查看当前配置（隐藏敏感信息）。"""
    return get_config_summary()


@app.get("/api/tools", response_model=list[ToolInfo])
async def list_tools():
    """列出所有可用工具及其描述。"""
    tools = get_all_tools()
    return [
        ToolInfo(name=t.name, description=t.description.split("\n")[0] if t.description else "")
        for t in tools
    ]


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """发送任务给 Agent 并获取完整回复（非流式）。

    示例请求:
    ```json
    {
        "message": "帮我搜索今天的最新科技新闻，并总结成一份 Markdown 报告",
        "thread_id": "user-001"
    }
    ```
    """
    logger.info(f"📨 API 请求 (thread={request.thread_id}): {request.message[:100]}...")

    try:
        agent = get_agent()
        config = {"configurable": {"thread_id": request.thread_id}}

        result = agent.invoke(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
        )

        # 提取最后一条 AI 消息
        messages = result.get("messages", [])
        response_text = ""
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content:
                response_text = msg.content
                break

        if not response_text:
            response_text = "[Agent 未生成回答，请重试]"

        return ChatResponse(response=response_text, thread_id=request.thread_id)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"处理请求失败: {e}")
        raise HTTPException(status_code=500, detail=f"内部错误: {str(e)}")


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式发送任务，使用 Server-Sent Events (SSE) 逐步返回结果。

    适用于需要展示 Agent 中间步骤的前端界面。
    """
    logger.info(f"📨 流式 API 请求 (thread={request.thread_id}): {request.message[:100]}...")

    async def event_generator():
        try:
            for event in run_agent_stream(request.message, request.thread_id):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# --- 启动入口 ---

if __name__ == "__main__":
    import uvicorn

    logger.info(f"启动 FastAPI 服务: http://{API_HOST}:{API_PORT}")
    logger.info(f"API 文档: http://{API_HOST}:{API_PORT}/docs")
    uvicorn.run(
        "api:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level="info",
    )
