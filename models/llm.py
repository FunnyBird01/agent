"""
============================================================
办公自动化智能 Agent - LLM 模型层
============================================================
封装 DeepSeek API 调用（OpenAI 兼容协议），提供 Function Calling 能力。
"""

from langchain_openai import ChatOpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from utils.logger import get_logger

logger = get_logger(__name__)

# 全局 LLM 实例缓存
_llm_instance: ChatOpenAI | None = None


def get_llm(
    temperature: float = 0.1,
    max_tokens: int = 4096,
    force_reload: bool = False,
) -> ChatOpenAI:
    """获取 DeepSeek LLM 实例（单例模式）。

    使用 OpenAI 兼容协议连接 DeepSeek API，
    返回配置好 Function Calling 能力的 ChatOpenAI 实例。

    Args:
        temperature: 温度参数 (0-2)，越低越稳定
        max_tokens: 最大输出 token 数
        force_reload: 是否强制重新创建实例

    Returns:
        配置好的 ChatOpenAI 实例

    Raises:
        ValueError: 如果 API Key 未配置
    """
    global _llm_instance

    if _llm_instance is not None and not force_reload:
        return _llm_instance

    if not DEEPSEEK_API_KEY:
        raise ValueError(
            "DEEPSEEK_API_KEY 未设置。请在 .env 文件中配置:\n"
            "  DEEPSEEK_API_KEY=sk-xxxxx\n"
            "获取地址: https://platform.deepseek.com/api_keys"
        )

    logger.info(f"初始化 DeepSeek LLM: model={DEEPSEEK_MODEL}, base_url={DEEPSEEK_BASE_URL}")

    _llm_instance = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        api_key=DEEPSEEK_API_KEY,
        base_url=DEEPSEEK_BASE_URL,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=120,
        max_retries=3,
    )

    return _llm_instance


def test_connection() -> bool:
    """测试 DeepSeek API 连接是否正常。

    Returns:
        True 表示连接成功
    """
    try:
        llm = get_llm()
        response = llm.invoke("你好，请回复'连接成功'")
        logger.info(f"API 连接测试成功: {response.content[:50]}...")
        return True
    except Exception as e:
        logger.error(f"API 连接测试失败: {e}")
        return False
