"""
============================================================
办公自动化智能 Agent - 日志工具
============================================================
提供统一的结构化日志输出。
"""

import logging
import sys
from config import LOG_LEVEL


def setup_logger(name: str = "agent") -> logging.Logger:
    """创建并配置一个 logger 实例。

    Args:
        name: Logger 名称，默认为 "agent"

    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    # 控制台输出
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    # 格式
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.propagate = False

    return logger


# 默认 logger 实例
_default_logger = setup_logger()


def get_logger(name: str = "agent") -> logging.Logger:
    """获取一个 logger 实例。"""
    return logging.getLogger(name) if logging.getLogger(name).handlers else setup_logger(name)
