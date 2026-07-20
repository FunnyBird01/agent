"""
============================================================
办公自动化智能 Agent - 文档读写工具
============================================================
支持 TXT、Markdown、DOCX 格式文档的读取和写入。
"""

from pathlib import Path

from langchain_core.tools import tool

from config import WORKSPACE_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

# 支持的文件格式
_SUPPORTED_READ_FORMATS = {".txt", ".md", ".markdown", ".docx"}
_SUPPORTED_WRITE_FORMATS = {".txt", ".md", ".markdown", ".docx"}


def _resolve_path(filename: str) -> Path:
    """解析文件路径，确保在工作区目录内。

    Args:
        filename: 文件名或相对路径

    Returns:
        解析后的绝对路径
    """
    path = Path(filename)
    if not path.is_absolute():
        path = WORKSPACE_DIR / path
    return path.resolve()


@tool
def read_document(filepath: str) -> str:
    """读取文档内容。支持 TXT、Markdown (.md) 和 Word (.docx) 格式。

    适用场景:
    - 阅读用户提供的工作区文件
    - 获取之前生成并保存的文档内容
    - 查看 Markdown 笔记或报告

    Args:
        filepath: 文件名或路径（相对于工作区目录 {workspace}）

    Returns:
        文档的完整文本内容
    """

    logger.info(f"📖 读取文档: {filepath}")

    path = _resolve_path(filepath)

    if not path.exists():
        return (
            f"错误: 文件不存在 - {path}\n"
            f"工作区目录: {WORKSPACE_DIR}\n"
            f"可用文件: {list(WORKSPACE_DIR.glob('*'))}"
        )

    suffix = path.suffix.lower()
    if suffix not in _SUPPORTED_READ_FORMATS:
        return (
            f"错误: 不支持的文件格式 '{suffix}'。\n"
            f"支持的读取格式: {', '.join(sorted(_SUPPORTED_READ_FORMATS))}"
        )

    try:
        if suffix == ".docx":
            from docx import Document

            doc = Document(str(path))
            paragraphs = []
            for p in doc.paragraphs:
                if p.text.strip():
                    # 检测标题样式
                    if p.style.name.startswith("Heading"):
                        level = int(p.style.name.split()[-1]) if p.style.name != "Heading" else 1
                        prefix = "#" * level
                        paragraphs.append(f"{prefix} {p.text}")
                    else:
                        paragraphs.append(p.text)

            content = "\n\n".join(paragraphs)
            if not content:
                content = "[文档为空或仅包含非文本内容]"

        else:
            # txt, md, markdown
            content = path.read_text(encoding="utf-8")

        # 限制输出长度
        if len(content) > 8000:
            content = content[:8000] + "\n\n... [文档过长，已截断至前 8000 字符]"

        return f"## 文档内容: {path.name}\n\n{content}"

    except UnicodeDecodeError:
        # 尝试其他编码
        try:
            content = path.read_text(encoding="gbk")
            return f"## 文档内容: {path.name} (GBK 编码)\n\n{content}"
        except Exception:
            return f"错误: 无法解码文件 {path.name}，可能不是文本文件。"

    except ImportError:
        return "错误: python-docx 库未安装。请运行: pip install python-docx>=1.0.0"
    except Exception as e:
        logger.error(f"读取文档失败: {e}")
        return f"读取文档时出现错误: {str(e)}"


@tool
def write_document(content: str, filename: str, mode: str = "w") -> str:
    """将内容写入文档文件。支持 TXT、Markdown (.md) 和 Word (.docx) 格式。

    适用场景:
    - 保存生成的周报、日报、总结等文档
    - 导出分析结果到 Markdown 文件
    - 创建 Word 格式的正式报告

    Args:
        content: 要写入的文本内容（支持 Markdown 格式）
        filename: 文件名（如 report.md, 周报.docx, notes.txt）
        mode: 写入模式，"w"=覆盖写入, "a"=追加写入（仅 txt/md 支持追加）

    Returns:
        写入结果确认
    """

    logger.info(f"📝 写入文档: {filename}, mode={mode}")

    path = _resolve_path(filename)
    suffix = path.suffix.lower()

    if suffix not in _SUPPORTED_WRITE_FORMATS:
        return (
            f"错误: 不支持的文件格式 '{suffix}'。\n"
            f"支持的写入格式: {', '.join(sorted(_SUPPORTED_WRITE_FORMATS))}"
        )

    try:
        if suffix == ".docx":
            if mode == "a":
                return "错误: DOCX 格式不支持追加模式，请使用覆盖模式 ('w')。"

            from docx import Document

            doc = Document()

            # 添加标题
            doc.add_heading(path.stem, level=0)

            # 按段落处理 Markdown 内容
            for line in content.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("## "):
                    doc.add_heading(line[3:], level=2)
                elif line.startswith("# "):
                    doc.add_heading(line[2:], level=1)
                elif line.startswith("- "):
                    doc.add_paragraph(line[2:], style="List Bullet")
                elif line.startswith("```"):
                    continue  # 跳过代码块标记
                else:
                    doc.add_paragraph(line)

            doc.save(str(path))

        else:
            # txt, md, markdown
            write_mode = "a" if mode == "a" else "w"
            with open(path, write_mode, encoding="utf-8") as f:
                f.write(content)
                if write_mode == "w" and not content.endswith("\n"):
                    f.write("\n")

        return (
            f"✅ 文档已成功写入!\n"
            f"**文件**: {path}\n"
            f"**大小**: {path.stat().st_size} 字节\n"
            f"**格式**: {suffix}"
        )

    except ImportError:
        return "错误: python-docx 库未安装。请运行: pip install python-docx>=1.0.0"
    except Exception as e:
        logger.error(f"写入文档失败: {e}")
        return f"写入文档时出现错误: {str(e)}"
