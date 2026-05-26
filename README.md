# PaperMind AI

> 面向研究生与科研人员的 AI 论文智能问答系统

PaperMind AI 是一个企业级 RAG (检索增强生成) 系统，支持上传 PDF 论文、自动解析、语义检索，并通过 DeepSeek 大模型进行智能问答。

## 技术栈

| 层 | 技术 |
|------|------|
| **前端** | Vue3 + TypeScript + Vite + Element Plus + Pinia |
| **后端** | FastAPI + LangChain + ChromaDB + Pydantic |
| **Embedding** | BAAI/bge-m3 (sentence-transformers) |
| **LLM** | DeepSeek API (deepseek-chat) |
| **存储** | SQLite (会话) + ChromaDB (向量) + 本地文件系统 |

## 系统架构

```
frontend/                  backend/
├── src/                   ├── api/            # HTTP 入口 (表现层)
│   ├── api/     ← Axios → ├── domain/         # 业务逻辑 (领域层)
│   ├── stores/  ← Pinia → │   ├── services/   # 服务编排
│   ├── components/        │   ├── models/     # 领域模型
│   └── views/             │   └── interfaces/ # 抽象接口
│                          ├── infrastructure/ # 具体实现 (基础设施层)
│                          │   ├── database/   # ChromaDB + SQLite
│                          │   ├── embedding/  # BAAI/bge-m3
│                          │   ├── llm/        # DeepSeek API
│                          │   ├── parser/     # PDF 解析
│                          │   └── storage/    # 文件存储
│                          ├── agents/         # Agent 扩展 (预留)
│                          ├── memory/         # Memory 扩展 (预留)
│                          └── workflow/       # Workflow 扩展 (预留)
```

### RAG 流程

```
PDF 上传 → PDF 解析 (PyMuPDF)
         → 文本切分 (RecursiveCharacterTextSplitter)
         → Embedding 向量化 (BAAI/bge-m3)
         → 向量存储 (ChromaDB)
         → 用户提问 → 语义检索 → Prompt 组装 → DeepSeek 流式回答
                                                              ↓
                                                    引用来源 + Markdown 渲染
```

## 快速开始

### 前置条件

- Python 3.11+
- Node.js 18+
- DeepSeek API Key ([获取](https://platform.deepseek.com))

### 1. 克隆项目

```bash
git clone <repo-url>
cd papermind-ai
```

### 2. 后端配置与启动

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key:
# DEEPSEEK_API_KEY=sk-your-key-here

# 启动服务 (开发模式)
uvicorn main:app --reload --port 8000
```

### 3. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

打开 `http://localhost:5173` 即可使用。

## API 接口

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/v1/health` | 健康检查 |
| `POST` | `/api/v1/papers/upload` | 上传 PDF 论文 |
| `GET` | `/api/v1/papers` | 论文列表 (分页) |
| `GET` | `/api/v1/papers/{id}` | 论文详情 |
| `DELETE` | `/api/v1/papers/{id}` | 删除论文 |
| `POST` | `/api/v1/sessions` | 创建会话 |
| `GET` | `/api/v1/sessions` | 会话列表 |
| `GET` | `/api/v1/sessions/{id}` | 会话详情 |
| `PATCH` | `/api/v1/sessions/{id}` | 更新会话 |
| `DELETE` | `/api/v1/sessions/{id}` | 删除会话 |
| `POST` | `/api/v1/sessions/{id}/chat` | 流式 RAG 问答 (SSE) |
| `POST` | `/api/v1/sessions/{id}/ask` | 非流式问答 |
| `GET` | `/api/v1/sessions/{id}/messages` | 消息历史 |
| `GET` | `/api/v1/search` | 语义搜索 |

完整 API 文档: `http://localhost:8000/docs`

## 功能

- **PDF 论文管理**: 上传、解析、删除
- **自动解析与索引**: PDF 文本提取 → 智能切分 → 向量化存储
- **语义检索**: 基于 bge-m3 的相似度搜索 + MMR 多样性重排序
- **RAG 问答**: 基于论文上下文的 DeepSeek 智能回答，带引用来源
- **流式输出**: SSE 逐字渲染，类 ChatGPT 体验
- **多轮对话**: 对话历史管理，上下文保持
- **会话管理**: 多会话切换、历史记录

## 项目结构

```
papermind-ai/
├── backend/                    # FastAPI 后端
│   ├── api/v1/endpoints/       # API 路由
│   ├── core/                   # 配置、常量、异常
│   ├── domain/                 # 业务逻辑层
│   │   ├── models/             # 领域模型
│   │   ├── services/           # 业务服务
│   │   └── interfaces/         # 抽象接口
│   ├── infrastructure/         # 基础设施实现
│   │   ├── database/           # ChromaDB + SQLite
│   │   ├── embedding/          # BAAI/bge-m3
│   │   ├── llm/                # DeepSeek API
│   │   ├── parser/             # PDF 解析
│   │   └── storage/            # 文件存储
│   ├── agents/                 # Agent 扩展 (预留)
│   ├── memory/                 # Memory 扩展 (预留)
│   └── workflow/               # Workflow 扩展 (预留)
├── frontend/                   # Vue3 前端
│   ├── src/
│   │   ├── api/                # Axios API 客户端
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── components/         # 组件
│   │   │   ├── chat/           # 对话相关
│   │   │   ├── paper/          # 论文相关
│   │   │   ├── layout/         # 布局
│   │   │   └── common/         # 通用
│   │   ├── views/              # 页面
│   │   └── router/             # 路由
│   └── ...配置文件
└── README.md
```

## 设计原则

- **分层架构**: 表现层 → 领域层 → 基础设施层，层间通过接口解耦
- **依赖倒置**: 领域层定义接口，基础设施层实现，可随时替换组件
- **每论文独立 Collection**: ChromaDB 中每篇论文独立 Collection，隔离性好
- **跨页合并切分**: 先合并全文再切分，避免句子被页边界截断
- **MMR 重排序**: 检索结果多样性优化，避免信息冗余

## 扩展预留

- **Agent 系统**: 科研问答、写作助手、审稿助手等 LLM Agent
- **Memory 系统**: 滑动窗口记忆、摘要记忆、跨会话语义记忆
- **Workflow 引擎**: DAG 工作流编排，支持复杂任务流水线

## 许可证

MIT
