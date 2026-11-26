# YashanDB 文档问答系统 🧠

基于 **LlamaIndex + LangChain 双引擎**的 RAG 知识库问答系统，数据源为崖山数据库 (YashanDB) 官方文档。

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green)
![React](https://img.shields.io/badge/React-18-blue)
![Tailwind](https://img.shields.io/badge/Tailwind-3.4-38bdf8)

## ✨ 特性

- 🔍 **智能问答** — 基于 YashanDB 3115 页官方文档，支持 SQL 语法、安装指导、性能调优等问题
- 🔄 **双引擎对比** — LlamaIndex vs LangChain，同一个问题两个引擎同时回答，直观对比效果
- 📄 **文档管理** — 内置爬虫自动抓取文档，支持分类筛选、重建索引
- 📊 **批量评测** — 预设测试问题集，一键对比两个引擎的延迟和准确率
- 🌙 **暗色模式** — 支持亮色/暗色主题切换
- 🐳 **Docker 部署** — docker-compose 一键启动

## 🏗️ 架构

```
React (shadcn/ui + Tailwind)  ←→  FastAPI  ←→  ChromaDB
                                      ↕
                              LlamaIndex / LangChain
                                      ↕
                              通义千问 (qwen3-max + text-embedding-v3)
```

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <repo-url>
cd rag_test
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，设置你的 DASHSCOPE_API_KEY
```

### 3. Docker 一键启动

```bash
docker-compose up -d
```

访问：
- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

### 4. 本地开发（不用 Docker）

```bash
# 后端
cd rag_test
pip install -r backend/requirements.txt
python scripts/ingest.py  # 爬取文档 + 入库

# 启动后端
uvicorn backend.app.main:app --reload

# 前端
cd frontend
npm install
npm run dev
```

## 📂 项目结构

```
rag_test/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 入口
│   │   ├── config.py          # 配置
│   │   ├── engines/           # RAG 引擎
│   │   │   ├── llama_engine.py
│   │   │   ├── langchain_engine.py
│   │   │   └── base_engine.py
│   │   ├── ingestion/         # 文档处理
│   │   │   ├── loader.py
│   │   │   ├── splitter.py
│   │   │   └── embedding.py
│   │   ├── vectorstore/       # 向量存储
│   │   │   └── chroma_manager.py
│   │   └── routers/           # API 路由
│   └── requirements.txt
├── frontend/                   # React 前端
│   └── src/
│       ├── pages/
│       │   ├── ChatPage.tsx
│       │   ├── DocumentsPage.tsx
│       │   └── ComparePage.tsx
│       └── api/client.ts
├── crawler/                    # 文档爬虫
│   ├── yashandb_crawler.py
│   ├── sitemap_parser.py
│   └── html_parser.py
├── scripts/
│   └── ingest.py              # 入库脚本
├── evaluation/                 # 评测
│   ├── benchmark.py
│   └── test_questions.json
├── docs/
│   └── design-spec.md         # 设计文档
├── docker-compose.yml
└── README.md
```

## 🔧 技术选型

| 组件 | 技术 | 说明 |
|------|------|------|
| 前端框架 | React 18 + TypeScript | |
| UI 组件 | shadcn/ui + Tailwind CSS | 2026 最流行的现代 UI 方案 |
| 后端框架 | FastAPI | 高性能异步 API |
| RAG 引擎 1 | LlamaIndex | 专注 RAG 的框架 |
| RAG 引擎 2 | LangChain | 通用 LLM 应用框架 |
| 向量数据库 | ChromaDB | 轻量级本地向量存储 |
| LLM | 通义千问 (qwen3-max) | 中文能力强 |
| Embedding | 通义千问 (text-embedding-v3) | 1024 维，中文优化 |
| 部署 | Docker + docker-compose | 一键启动 |

## 📊 数据源

- **文档站**: https://cod-doc.yasdb.com/yashandb/23.4alpha/zh/
- **总页面**: 3,115 页
- **MVP 选取**: ~230 页核心文档
- **分类**: 产品概述、SQL 语句、数据库管理、性能调优、安装指南等

## 📝 License

MIT
