#!/usr/bin/env python
"""
============================================================
办公自动化智能 Agent - 统一入口
============================================================

启动方式:
    # Streamlit Web 聊天界面（推荐）
    python main.py

    # FastAPI 服务端
    python main.py --api

    # 命令行单次任务
    python main.py --cli "帮我搜索今天的科技新闻并总结"

    # 测试连接
    python main.py --test

    # 查看配置
    python main.py --config
"""

import argparse
import sys
from config import validate_config, get_config_summary


def run_streamlit():
    """启动 Streamlit Web 界面。"""
    print("🚀 启动 Streamlit Web 界面...")
    import subprocess
    from pathlib import Path

    ui_path = Path(__file__).parent / "ui" / "streamlit_app.py"
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(ui_path),
        "--server.port", "8501",
        "--browser.serverAddress", "localhost",
    ])


def run_api():
    """启动 FastAPI 服务端。"""
    print("🚀 启动 FastAPI 服务端...")
    import subprocess
    subprocess.run([
        sys.executable, "-m", "uvicorn",
        "api:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload",
    ])


def run_cli(task: str):
    """命令行单次任务执行。"""
    from core.agent import run_agent

    print(f"\n📨 任务: {task}\n")
    print("=" * 60)
    print("🤖 Agent 处理中...\n")

    result = run_agent(task)
    print(result)
    print("\n" + "=" * 60)


def run_test():
    """测试 LLM 连接。"""
    print("🔍 测试 DeepSeek API 连接...\n")
    from models.llm import test_connection

    ok = test_connection()
    if ok:
        print("✅ 连接成功! LLM 工作正常。")
    else:
        print("❌ 连接失败。请检查:")
        print("   1. .env 文件中 DEEPSEEK_API_KEY 是否正确")
        print("   2. 网络是否能访问 api.deepseek.com")
        print("   3. API Key 是否有可用额度")


def run_config():
    """显示当前配置。"""
    print("📋 当前配置:\n")
    for key, val in get_config_summary().items():
        print(f"  {key}: {val}")


def main():
    parser = argparse.ArgumentParser(
        description="办公自动化智能 Agent - 基于 LangGraph + ReAct",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py                         # 启动 Streamlit 界面
  python main.py --api                   # 启动 FastAPI 服务
  python main.py --cli "你的任务描述"     # 命令行单次执行
  python main.py --test                  # 测试 LLM 连接
  python main.py --config                # 查看配置
        """,
    )

    parser.add_argument(
        "--api",
        action="store_true",
        help="启动 FastAPI 服务端（端口 8000）",
    )
    parser.add_argument(
        "--cli",
        type=str,
        metavar="TASK",
        help="命令行模式，直接执行任务",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="测试 DeepSeek API 连接",
    )
    parser.add_argument(
        "--config",
        action="store_true",
        help="查看当前配置",
    )

    args = parser.parse_args()

    # 验证配置（--config 模式不需要）
    if not args.config:
        validate_config()

    # 路由到对应模式
    if args.api:
        run_api()
    elif args.cli:
        run_cli(args.cli)
    elif args.test:
        run_test()
    elif args.config:
        run_config()
    else:
        # 默认: Streamlit 界面
        run_streamlit()


if __name__ == "__main__":
    main()
