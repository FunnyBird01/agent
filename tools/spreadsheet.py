"""
============================================================
办公自动化智能 Agent - 表格解析工具
============================================================
基于 Pandas 的 Excel (.xlsx/.xls) 和 CSV 文件解析与分析。
"""

from pathlib import Path

from langchain_core.tools import tool

from config import WORKSPACE_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

_SUPPORTED_FORMATS = {".csv", ".xlsx", ".xls"}


@tool
def parse_spreadsheet(filepath: str, sheet_name: str = "") -> str:
    """解析电子表格文件，返回数据概览和统计信息。
    支持 CSV 和 Excel (.xlsx/.xls) 格式。

    返回内容包括:
    - 表格基本信息（行列数、列名、数据类型）
    - 前 10 行数据预览
    - 数值列的统计摘要（均值、标准差、最大/最小值等）
    - 缺失值统计

    Tips: 先用此工具了解数据结构和质量，再用 execute_code 做深度分析。

    Args:
        filepath: 文件名或路径（相对于工作区目录 {workspace}）
        sheet_name: Excel 工作表名称（仅 Excel 需要，默认读第一个表）

    Returns:
        表格数据的结构化摘要（Markdown 格式）
    """

    logger.info(f"📊 解析表格: {filepath}, sheet={sheet_name or '(默认)'}")

    path = Path(filepath)
    if not path.is_absolute():
        path = WORKSPACE_DIR / path
    path = path.resolve()

    if not path.exists():
        return (
            f"错误: 文件不存在 - {path}\n"
            f"工作区目录: {WORKSPACE_DIR}\n"
            f"可用文件: {list(WORKSPACE_DIR.glob('*'))}"
        )

    suffix = path.suffix.lower()
    if suffix not in _SUPPORTED_FORMATS:
        return (
            f"错误: 不支持的文件格式 '{suffix}'。\n"
            f"支持的格式: {', '.join(sorted(_SUPPORTED_FORMATS))}"
        )

    try:
        import pandas as pd

        # 读取文件
        if suffix == ".csv":
            df = pd.read_csv(path, encoding="utf-8")
        elif suffix == ".xls":
            df = pd.read_excel(path, sheet_name=sheet_name or 0, engine="xlrd")
        else:  # .xlsx
            df = pd.read_excel(path, sheet_name=sheet_name or 0, engine="openpyxl")

        # --- 构建输出 ---
        parts = [f"## 📊 表格解析: {path.name}\n"]

        # 1. 基本信息
        parts.append("### 📋 基本信息")
        parts.append(f"- **行数**: {df.shape[0]:,}")
        parts.append(f"- **列数**: {df.shape[1]:,}")
        parts.append(f"- **内存占用**: {df.memory_usage(deep=True).sum() / 1024:.1f} KB")
        parts.append("")

        # 2. 列信息
        parts.append("### 📌 列信息")
        col_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            non_null = df[col].notna().sum()
            null_count = df[col].isna().sum()
            null_pct = (null_count / len(df) * 100) if len(df) > 0 else 0
            unique = df[col].nunique()
            col_info.append(
                f"| `{col}` | {dtype} | {non_null:,}/{len(df):,} | {null_pct:.1f}% | {unique:,} |"
            )

        parts.append("| 列名 | 类型 | 非空值 | 缺失率 | 唯一值数 |")
        parts.append("|------|------|--------|--------|----------|")
        parts.extend(col_info)
        parts.append("")

        # 3. 前 10 行预览
        parts.append("### 🔍 数据预览（前 10 行）")
        # 转成 Markdown 表格
        preview_df = df.head(10)
        parts.append(preview_df.to_markdown(index=True) if hasattr(preview_df, "to_markdown") else str(preview_df))
        parts.append("")

        # 4. 数值列统计
        numeric_cols = df.select_dtypes(include=["number"]).columns
        if len(numeric_cols) > 0:
            parts.append("### 📈 数值列统计")
            desc = df[numeric_cols].describe()
            parts.append(desc.to_markdown() if hasattr(desc, "to_markdown") else str(desc))
            parts.append("")

        # 5. 缺失值汇总
        null_summary = df.isnull().sum()
        null_summary = null_summary[null_summary > 0]
        if len(null_summary) > 0:
            parts.append("### ⚠️ 缺失值汇总")
            for col, count in null_summary.items():
                pct = count / len(df) * 100
                parts.append(f"- `{col}`: {count} 个缺失 ({pct:.1f}%)")
        else:
            parts.append("### ✅ 数据完整性: 无缺失值")

        return "\n".join(parts)

    except UnicodeDecodeError:
        # CSV 编码问题
        try:
            import pandas as pd
            df = pd.read_csv(path, encoding="gbk")
            return f"## 📊 表格解析: {path.name} (GBK 编码)\n\n{df.head(10).to_string()}\n\n... (请重新使用 UTF-8 保存文件)"
        except Exception:
            return f"错误: 无法解码文件 {path.name}。请确认文件编码为 UTF-8 或 GBK。"

    except ImportError as e:
        lib = str(e).split("'")[1] if "'" in str(e) else str(e)
        return (
            f"错误: 缺少必要的库。\n"
            f"请运行: pip install pandas openpyxl xlrd"
        )

    except Exception as e:
        logger.error(f"表格解析失败: {e}")
        return f"解析表格时出现错误: {type(e).__name__}: {str(e)}"
