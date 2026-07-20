# 基于 ReAct 的办公自动化智能 Agent

> 🤖 基于 LangGraph + Function Calling 搭建的多步规划办公智能体，支持联网搜索、代码执行、文档读写、表格解析等多工具调用。

## ✨ 核心特性

- **🧠 ReAct 推理框架**：基于 LangGraph 实现"推理-行动"循环，自动拆解复杂任务
- **🔗 多工具调用**：联网搜索、代码执行、文档读写、表格解析一站式解决
- **🌐 三种运行模式**：Streamlit Web 界面、FastAPI REST API、命令行模式
- **📊 数据处理能力**：内置 Pandas 数据分析，支持 Excel/CSV 文件解析
- **📝 文档生成**：自动生成 Markdown/Word 格式的周报、总结、报告

## 🏗️ 架构设计

```
用户输入
    │
    ▼
┌───────────────┐
│  Agent 推理节点  │ ←───┐
│  (LLM + 工具选择) │    │
└───────┬───────┘    │
        │            │
        ▼            │
   需要工具调用?      │
        │            │
   ┌────┴────┐       │
   │ Yes     │       │
   │ No      │       │
   └───┬─────┘       │
       │             │
   ┌───▼───┐         │
   │ 工具节点 │────────┘
   │ 执行工具 │
   └───────┘
```

## 🛠️ 技术栈

| 分类 | 技术 | 版本要求 |
|------|------|----------|
| Agent 框架 | LangGraph | >= 0.2.0 |
| LLM 接口 | LangChain Core | >= 0.3.0 |
| 大模型 | DeepSeek API | - |
| 网页搜索 | DuckDuckGo Search | >= 6.0.0 |
| HTML 解析 | BeautifulSoup4 | >= 4.12.0 |
| 文档处理 | python-docx | >= 1.0.0 |
| 表格分析 | Pandas / OpenPyXL | >= 2.0.0 |
| Web 服务 | FastAPI / Uvicorn | >= 0.110.0 |
| 前端界面 | Streamlit | >= 1.28.0 |

## 📁 项目结构

```
agent/
├── core/              # ReAct 推理核心
│   ├── agent.py       # LangGraph Agent 构建
│   ├── state.py       # 状态定义
│   └── prompts.py     # 系统提示词
├── models/            # 模型层
│   └── llm.py         # DeepSeek LLM 封装
├── tools/             # 工具集
│   ├── web_search.py  # 联网搜索
│   ├── code_executor.py # 代码执行
│   ├── document.py    # 文档读写
│   └── spreadsheet.py # 表格解析
├── ui/                # 前端界面
│   └── streamlit_app.py
├── utils/             # 工具类
│   └── logger.py
├── workspace/         # 工作区（文档存储）
├── .env.example       # 环境变量模板
├── .gitignore         # Git 忽略配置
├── config.py          # 全局配置
├── api.py             # FastAPI 服务端
├── main.py            # 统一入口
├── requirements.txt   # 依赖清单
└── Readme.md          # 项目文档
```

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd agent
```

### 2. 配置环境

复制环境变量模板并填写 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# DeepSeek API 密钥（必填）
# 获取地址: https://platform.deepseek.com/api_keys
DEEPSEEK_API_KEY=sk-your-api-key-here

# 可选配置
DEEPSEEK_MODEL=deepseek-chat
WORKSPACE_DIR=./workspace
LOG_LEVEL=INFO
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 运行服务

#### Streamlit Web 界面（推荐）

```bash
python main.py
```

访问: http://localhost:8501

#### FastAPI 服务端

```bash
python main.py --api
```

访问: http://localhost:8000  
API 文档: http://localhost:8000/docs

#### 命令行模式

```bash
python main.py --cli "帮我搜索今天的科技新闻并总结"
```

#### 测试连接

```bash
python main.py --test
```

## 🧰 工具能力

| 工具 | 名称 | 用途 |
|------|------|------|
| 🔍 `web_search` | 联网搜索 | 获取实时新闻、事实资料、技术文档 |
| 📄 `fetch_webpage` | 网页抓取 | 读取指定网页的完整内容 |
| 💻 `execute_code` | 代码执行 | 数据计算、统计分析、逻辑处理 |
| 📖 `read_document` | 文档读取 | 读取 TXT/MD/DOCX 文件 |
| ✏️ `write_document` | 文档写入 | 生成报告、周报、总结文档 |
| 📊 `parse_spreadsheet` | 表格解析 | 分析 Excel/CSV 数据结构 |

## 🌐 API 接口

### 健康检查

```
GET /api/health
```

响应示例：

```json
{
  "status": "ok",
  "version": "1.0.0",
  "tools_count": 6
}
```

### 发送任务

```
POST /api/chat
```

请求示例：

```json
{
  "message": "帮我搜索今天的最新科技新闻，并总结成一份 Markdown 报告",
  "thread_id": "user-001"
}
```

响应示例：

```json
{
  "response": "## 今日科技新闻总结...",
  "thread_id": "user-001"
}
```

### 流式响应

```
POST /api/chat/stream
```

返回 Server-Sent Events (SSE)，逐步推送中间步骤和结果。

### 列出工具

```
GET /api/tools
```

### 查看配置

```
GET /api/config
```

## 📝 使用示例

### 示例 1：生成周报

```bash
python main.py --cli "帮我搜索本周 AI 行业新闻，生成一份周报"
```

### 示例 2：数据分析

```bash
python main.py --cli "读取工作区的 sales.xlsx 文件，分析本月销售数据并可视化"
```

### 示例 3：文档总结

```bash
python main.py --cli "读取工作区的项目文档，总结项目核心内容"
```

## ⚙️ 配置参数

| 参数 | 环境变量 | 默认值 | 说明 |
|------|----------|--------|------|
| API Key | `DEEPSEEK_API_KEY` | - | DeepSeek API 密钥（必填） |
| API 地址 | `DEEPSEEK_BASE_URL` | https://api.deepseek.com | DeepSeek API 端点 |
| 模型 | `DEEPSEEK_MODEL` | deepseek-chat | 模型名称 |
| 工作区 | `WORKSPACE_DIR` | ./workspace | 文件读写目录 |
| 日志级别 | `LOG_LEVEL` | INFO | 日志输出级别 |
| 最大迭代 | `MAX_ITERATIONS` | 15 | ReAct 推理最大步数 |
| 代码超时 | `CODE_EXEC_TIMEOUT` | 30 | 代码执行超时（秒） |
| API 端口 | `API_PORT` | 8000 | FastAPI 服务端口 |
| 界面端口 | `STREAMLIT_PORT` | 8501 | Streamlit 端口 |

## 📋 工作区说明

`workspace/` 目录是 Agent 的文件读写根目录：
- Agent 生成的文档会保存在此目录
- 上传的文件需放入此目录才能被 Agent 访问
- 目录内容会被 `.gitignore` 忽略，不会上传到版本控制

## 📜 许可证

MIT License