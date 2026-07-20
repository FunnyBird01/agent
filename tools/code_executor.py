"""
============================================================
办公自动化智能 Agent - 代码执行工具
============================================================
安全的 Python 代码沙箱执行器，支持超时控制和输出捕获。
"""

import subprocess
import tempfile
import os
from pathlib import Path

from langchain_core.tools import tool

from config import CODE_EXEC_TIMEOUT, WORKSPACE_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

# 预装库检查脚本
_CHECK_IMPORTS = """
import sys, os, json, math, datetime, re, collections, itertools, functools
try:
    import pandas as pd
    import numpy as np
    HAS_DATA_LIBS = True
except ImportError:
    HAS_DATA_LIBS = False
print(f"Python {sys.version}")
print(f"pandas/numpy 可用: {HAS_DATA_LIBS}")
"""


@tool
def execute_code(code: str) -> str:
    """在安全沙箱中执行 Python 代码并返回输出。
    用于数据计算、统计分析、数据处理、图表数据生成等任务。

    可用库:
    - 标准库: json, math, datetime, re, collections, itertools, functools, statistics
    - 数据处理: pandas (as pd), numpy (as np)
    - 注意: matplotlib 不可用，请用 print() 输出计算结果

    使用规则:
    1. 使用 print() 输出结果
    2. 代码将在独立进程中执行，有 {timeout} 秒超时
    3. 工作目录为 ./workspace/，可读取该目录下的文件
    4. 不要尝试安装库、访问网络、修改系统文件

    Args:
        code: 要执行的 Python 代码字符串

    Returns:
        标准输出和标准错误的内容
    """

    logger.info(f"💻 执行代码 ({len(code)} 字符)")

    # 添加必要的 import 前缀
    full_code = f"""
import sys, os, json, math, datetime, re, collections, itertools, functools, statistics
try:
    import pandas as pd
    import numpy as np
except ImportError:
    pass

{code}
"""

    # 写入临时文件
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
            encoding="utf-8",
        ) as f:
            f.write(full_code)
            tmp_path = f.name

        # 在子进程中执行
        result = subprocess.run(
            ["python", tmp_path],
            capture_output=True,
            text=True,
            timeout=CODE_EXEC_TIMEOUT,
            cwd=str(WORKSPACE_DIR),
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

        output_parts = []

        if result.stdout:
            output_parts.append(f"```\n{result.stdout.rstrip()}\n```")

        if result.stderr:
            output_parts.append(f"**stderr**:\n```\n{result.stderr.rstrip()}\n```")

        if not output_parts:
            output_parts.append("[代码执行完毕，无输出]")

        return "\n\n".join(output_parts)

    except subprocess.TimeoutExpired:
        return f"[执行超时] 代码运行超过 {CODE_EXEC_TIMEOUT} 秒，已自动终止。请优化代码逻辑。"

    except FileNotFoundError:
        return "[错误] 未找到 Python 解释器。请确认 Python 已安装并加入 PATH。"

    except Exception as e:
        logger.error(f"代码执行异常: {e}")
        return f"[执行错误] {type(e).__name__}: {str(e)}"

    finally:
        # 清理临时文件
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
