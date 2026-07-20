"""
============================================================
办公自动化智能 Agent - 工具集
============================================================
汇总所有可用工具，提供统一的工具获取接口。
"""

from .web_search import web_search, fetch_webpage
from .code_executor import execute_code
from .document import read_document, write_document
from .spreadsheet import parse_spreadsheet


def get_all_tools() -> list:
    """获取所有可用工具的列表。

    Returns:
        按功能分组的工具列表，供 LangGraph Agent 使用
    """
    return [
        # 信息获取
        web_search,
        fetch_webpage,
        # 代码执行
        execute_code,
        # 文档操作
        read_document,
        write_document,
        # 表格分析
        parse_spreadsheet,
    ]


__all__ = [
    "web_search",
    "fetch_webpage",
    "execute_code",
    "read_document",
    "write_document",
    "parse_spreadsheet",
    "get_all_tools",
]
