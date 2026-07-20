"""
============================================================
办公自动化智能 Agent - 联网搜索工具
============================================================
基于 DuckDuckGo 的免费联网搜索，以及 BeautifulSoup 网页内容抓取。
"""

from langchain_core.tools import tool
import requests
from bs4 import BeautifulSoup

from config import WEB_SEARCH_MAX_RESULTS, WEB_FETCH_MAX_CHARS
from utils.logger import get_logger

logger = get_logger(__name__)


@tool
def web_search(query: str) -> str:
    """联网搜索最新信息。当需要获取实时数据、新闻、事实资料时使用此工具。

    适用场景:
    - 搜索最新新闻和资讯
    - 查找事实性信息（人物、事件、概念等）
    - 获取当前日期或实时数据
    - 查找技术文档和解决方案

    Args:
        query: 搜索关键词，用空格分隔多个关键词

    Returns:
        搜索结果摘要，包含标题、URL 和摘要文本
    """
    logger.info(f"🔍 联网搜索: {query}")

    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=WEB_SEARCH_MAX_RESULTS))

        if not results:
            return f"未找到与「{query}」相关的搜索结果。"

        output_parts = [f"## 搜索结果: {query}\n"]
        for i, r in enumerate(results, 1):
            title = r.get("title", "无标题")
            href = r.get("href", "")
            body = r.get("body", "无摘要")
            output_parts.append(f"### {i}. {title}")
            output_parts.append(f"**链接**: {href}")
            output_parts.append(f"**摘要**: {body}")
            output_parts.append("")

        return "\n".join(output_parts)

    except ImportError:
        return (
            "错误: duckduckgo-search 库未安装。\n"
            "请运行: pip install duckduckgo-search>=6.0.0"
        )
    except Exception as e:
        logger.error(f"搜索失败: {e}")
        return f"搜索时出现错误: {str(e)}。请稍后重试或尝试其他关键词。"


@tool
def fetch_webpage(url: str) -> str:
    """抓取并解析指定网页的文本内容。当搜索结果不够详细，需要阅读具体网页时使用。

    Args:
        url: 要抓取的网页 URL（完整地址，包含 https://）

    Returns:
        网页的纯文本内容（截取前 {WEB_FETCH_MAX_CHARS} 字符）
    """
    logger.info(f"📄 抓取网页: {url}")

    if not url.startswith("http"):
        url = "https://" + url

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        response.encoding = response.apparent_encoding

        soup = BeautifulSoup(response.text, "lxml")

        # 移除脚本和样式标签
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)

        # 压缩多个空行
        import re
        text = re.sub(r"\n{3,}", "\n\n", text)

        if len(text) > WEB_FETCH_MAX_CHARS:
            text = text[:WEB_FETCH_MAX_CHARS] + "\n\n... [内容已截断]"

        return f"## 网页内容: {url}\n\n{text}"

    except requests.Timeout:
        return f"错误: 请求 {url} 超时（15秒）。网站可能无法访问。"
    except requests.HTTPError as e:
        return f"错误: HTTP {e.response.status_code} - 无法访问 {url}"
    except Exception as e:
        logger.error(f"网页抓取失败: {e}")
        return f"抓取网页时出现错误: {str(e)}"
