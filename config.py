"""
============================================================
办公自动化智能 Agent - 全局配置
============================================================
集中管理所有配置项，从环境变量加载，提供合理的默认值。
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

# --- 项目根目录 ---
PROJECT_ROOT = Path(__file__).parent.resolve()

# --- DeepSeek API ---
DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# --- 工作区 ---
WORKSPACE_DIR: Path = Path(os.getenv("WORKSPACE_DIR", PROJECT_ROOT / "workspace"))
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

# --- 日志 ---
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# --- Agent 参数 ---
MAX_ITERATIONS: int = 15          # ReAct 最大迭代次数
CODE_EXEC_TIMEOUT: int = 30       # 代码执行超时（秒）
WEB_SEARCH_MAX_RESULTS: int = 5   # 每次搜索最大返回条数
WEB_FETCH_MAX_CHARS: int = 5000   # 网页抓取最大字符数

# --- API 服务 ---
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))

# --- Streamlit ---
STREAMLIT_PORT: int = int(os.getenv("STREAMLIT_PORT", "8501"))


def validate_config() -> bool:
    """验证必要配置是否就绪。返回 True 表示配置有效。"""
    if not DEEPSEEK_API_KEY:
        print("⚠️  警告: DEEPSEEK_API_KEY 未设置，将无法调用 LLM。")
        print("   请在 .env 文件中设置: DEEPSEEK_API_KEY=sk-xxxxx")
        return False
    return True


def get_config_summary() -> dict:
    """获取配置摘要（隐藏敏感信息）。"""
    return {
        "model": DEEPSEEK_MODEL,
        "base_url": DEEPSEEK_BASE_URL,
        "api_key_set": bool(DEEPSEEK_API_KEY),
        "workspace": str(WORKSPACE_DIR),
        "max_iterations": MAX_ITERATIONS,
        "code_timeout": CODE_EXEC_TIMEOUT,
        "log_level": LOG_LEVEL,
    }
