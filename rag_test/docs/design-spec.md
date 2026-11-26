# YashanDB 文档问答系统 - 设计方案 v1（粗稿）

> **项目定位**: 基于 YashanDB（崖山数据库）官方文档的 RAG 知识库问答系统
> **技术栈**: LlamaIndex + LangChain (双引擎) | ChromaDB | 通义千问 | FastAPI | React + shadcn/ui
> **数据源**: https://cod-doc.yasdb.com/yashandb/23.4alpha/zh/ （3115 页技术文档）

---

## 一、系统架构

```
                    ┌──────────────────────────────────┐
                    │        React 前端 (shadcn/ui)       │
                    │  ┌─────────┐ ┌─────────┐ ┌─────┐ │
                    │  │ 💬 问答  │ │ 📄 文档  │ │ 📊  │ │
                    │  │  Chat   │ │  Docs   │ │对比  │ │
                    │  └────┬────┘ └────┬────┘ └──┬──┘ │
                    └───────┼───────────┼─────────┼────┘
                            │           │         │
                    ┌───────┴───────────┴─────────┴────┐
                    │        FastAPI 后端                  │
                    │                                      │
                    │  /api/chat     - 问答接口             │
                    │  /api/docs     - 文档管理              │
                    │  /api/compare  - 双引擎对比            │
                    │  /api/crawl    - 文档抓取              │
                    │                                      │
                    │  ┌────────────────────────────────┐  │
                    │  │       RAG Engine Layer          │  │
                    │  │                                  │  │
                    │  │  🔵 LlamaIndex Engine            │  │
                    │  │     QueryFusionRetriever         │  │
                    │  │     + Chat Engine                │  │
                    │  │                                  │  │
                    │  │  🟢 LangChain Engine             │  │
                    │  │     RetrieverQA Chain            │  │
                    │  │     + ConversationBufferMemory   │  │
                    │  └──────────────┬─────────────────┘  │
                    └─────────────────┼────────────────────┘
                                      │
                    ┌─────────────────┴────────────────────┐
                    │         ChromaDB 向量数据库             │
                    │                                        │
                    │  Collection: yashandb_docs             │
                    │  ├── documents (text chunks)           │
                    │  ├── embeddings (通义千问 text-embedding-v3) │
                    │  └── metadatas (source, category, section) │
                    └────────────────────────────────────────┘

    ┌────────────────────────────────────────────────────┐
    │              文档采集层 (Crawler)                      │
    │                                                      │
    │  sitemap.xml → 获取全部 3115 个 URL                    │
    │  → 逐页爬取 HTML → 提取正文内容                         │
    │  → 清洗（去导航/页脚/代码高亮标签）                       │
    │  → 保存为 Markdown 文件                                │
    └────────────────────────────────────────────────────┘
```

---

## 二、数据源 & 文档采集

### 2.1 数据源概况

| 维度 | 数据 |
|------|------|
| 文档站 | https://cod-doc.yasdb.com/yashandb/23.4alpha/zh/ |
| 总页面数 | **3,115** |
| 构建工具 | VuePress 1.9.8（SSR 静态 HTML，可直接爬取） |
| 认证 | 公开可访问，无需登录 |
| Sitemap | https://cod-doc.yasdb.com/yashandb/23.4alpha/sitemap.xml ✅ 已验证可访问 (570KB) |

### 2.2 文档分类（MVP 选取策略）

**全量 3115 页太多，MVP 先选 ~200-300 页核心文档：**

| 分类 | 页面数 | MVP 选取 | 理由 |
|------|--------|----------|------|
| 产品概述 | 22 | ✅ 全选 | 基础概念，面试必问 |
| 产品概念 | 51 | ✅ 全选 | 架构/存储模型/事务等核心概念 |
| 快速入门 | 7 | ✅ 全选 | 新手最常用 |
| 安装指南 | 63 | ✅ 选 ~20 | 高频问题（安装/配置/故障） |
| SQL 语句 | 108 | ✅ 选 ~30 | SELECT/INSERT/CREATE 等高频语法 |
| 内置函数 | 318 | ⏳ 选 ~20 | 常用函数（日期/字符串/聚合） |
| 数据库管理 | 85 | ✅ 选 ~30 | 备份/恢复/存储/用户管理 |
| 开发指南 | 992 | ⏳ 选 ~20 | JDBC/Python 连接示例 |
| 性能调优 | 29 | ✅ 全选 | DBA 最关心的内容 |
| 安全 | 47 | ⏳ 选 ~15 | 审计/权限管理 |

**MVP 总计: ~230 页 → 预计 ~400-600 个 chunks**

### 2.3 文档爬虫设计

```python
# rag_test/crawler/yashandb_crawler.py

流程:
1. 读取 sitemap.xml → 解析所有 URL
2. 按分类过滤（MVP 只取核心分类）
3. 逐页请求 HTML → BeautifulSoup 提取:
   - 标题 (h1, h2, h3)
   - 正文 (.theme-default-content)
   - 面包屑路径 (导航层级)
4. 清洗:
   - 去除导航栏/侧边栏/页脚
   - 去除 SVG 图标
   - 保留代码块 (pre > code)
   - 转换为 Markdown 格式
5. 保存:
   - rag_test/raw_docs/{category}/{page_name}.md
   - 附带 metadata JSON (url, category, title, crawl_time)
```

### 2.4 文档切分策略

```python
# 使用 Markdown 感知切分（不是简单的字符切分）

策略:
1. 优先按 ## 二级标题切分（保持章节完整）
2. 如果单章节 > 2000 tokens → 按 ### 三级标题再切
3. 如果仍 > 2000 tokens → 按段落切分，保留 overlap

参数:
- chunk_size: 1000 tokens
- chunk_overlap: 200 tokens
- separators: ["\n## ", "\n### ", "\n\n", "\n"]

Metadata 注入（每个 chunk 都带）:
{
    "source_url": "https://cod-doc.yasdb.com/...",
    "category": "Database-Administration",
    "section": "Backup-and-Recovery",
    "title": "备份与恢复概述",
    "chunk_index": 3,
    "total_chunks": 8
}
```

---

## 三、RAG 引擎设计

### 3.1 Embedding 配置

```
模型: 通义千问 text-embedding-v3
API: https://dashscope.aliyuncs.com/compatible-mode/v1
维度: 1024 (text-embedding-v3 默认)
费用: 免费额度足够（0.7元/百万token）
批处理: 每批 25 条（API 限制）
```

### 3.2 🔵 LlamaIndex 引擎

```python
# rag_test/backend/engines/llama_index_engine.py

核心组件:
- Settings.llm = ChatOpenAI(base_url=qwen_url, model="qwen3-max")
- Settings.embed_model = DashScopeEmbedding(model="text-embedding-v3")
- Settings.chunk_size = 1024
- Settings.chunk_overlap = 200

向量存储:
- ChromaVectorStore (本地持久化 ./chroma_db_llamaindex)
- 加载: VectorStoreIndex.from_vector_store()

检索策略:
- VectorIndexRetriever (similarity_top_k=5)
- 可选: QueryFusionRetriever (结合 BM25 + 向量检索)

问答链:
- CondenseQuestionChatEngine (多轮对话 + 问题改写)
- 或 ReActChatEngine (带工具调用能力)

输出:
- response (回答文本)
- source_nodes (来源文档节点 + 分数)
- metadata (引擎名/耗时/token数)
```

### 3.3 🟢 LangChain 引擎

```python
# rag_test/backend/engines/langchain_engine.py

核心组件:
- llm = ChatOpenAI(base_url=qwen_url, model="qwen3-max")
- embeddings = DashScopeEmbeddings(model="text-embedding-v3")

向量存储:
- Chroma (本地持久化 ./chroma_db_langchain)
- 同一份数据，两个引擎各自维护一个 collection

检索策略:
- vectorstore.as_retriever(search_type="mmr", search_kwargs={"k": 5, "fetch_k": 10})
- MMR 去重，增加检索多样性

问答链:
- ConversationalRetrievalChain
- 或 LCEL: prompt | llm | output_parser
- 带 ConversationBufferWindowMemory (k=5)

输出:
- answer (回答文本)
- source_documents (来源文档 + 分数)
- metadata (引擎名/耗时/token数)
```

### 3.4 双引擎对比策略

```
同一个问题 → 同时发给两个引擎 → 并排返回

{
    "query": "YashanDB 如何备份数据库？",
    "llama_index": {
        "answer": "...",
        "sources": [{"content": "...", "score": 0.89, "source": "..."}],
        "latency_ms": 1230,
        "tokens_used": 850
    },
    "langchain": {
        "answer": "...",
        "sources": [{"content": "...", "score": 0.87, "source": "..."}],
        "latency_ms": 1450,
        "tokens_used": 920
    }
}
```

---

## 四、API 接口设计

### 4.1 问答接口

```
POST /api/chat
Body: {
    "query": "string",
    "engine": "llama_index" | "langchain" | "both",
    "session_id": "string",          // 多轮对话
    "top_k": 5,                       // 检索文档数
    "category_filter": "string|null"  // 可选：限定搜索范围
}

Response: {
    "answer": "string",
    "sources": [
        {
            "content": "string",
            "score": 0.89,
            "source_url": "https://...",
            "title": "string",
            "category": "string"
        }
    ],
    "latency_ms": 1230,
    "tokens_used": 850,
    "engine": "llama_index"
}
```

### 4.2 文档管理接口

```
GET    /api/docs                    # 文档列表（分页/分类筛选）
POST   /api/docs/crawl              # 触发爬虫抓取
GET    /api/docs/stats              # 文档统计（总数/分类/chunks数）
POST   /api/docs/reindex            # 重建索引
DELETE /api/docs/{id}               # 删除文档
```

### 4.3 对比评测接口

```
POST /api/compare/query
Body: { "query": "string", "test_questions": [...] }

Response: {
    "results": [
        {
            "query": "...",
            "llama_index": { "answer": "...", "latency_ms": 1230 },
            "langchain": { "answer": "...", "latency_ms": 1450 }
        }
    ],
    "summary": {
        "llama_index_avg_latency": 1200,
        "langchain_avg_latency": 1400,
        "total_questions": 10
    }
}
```

### 4.4 系统状态接口

```
GET /api/status
Response: {
    "vectorstore": {
        "total_documents": 230,
        "total_chunks": 523,
        "categories": {"product-overview": 22, ...}
    },
    "engines": {
        "llama_index": "ready",
        "langchain": "ready"
    },
    "llm": {
        "model": "qwen3-max",
        "embedding": "text-embedding-v3",
        "api_status": "ok"
    }
}
```

---

## 五、前端页面设计

### 5.1 💬 问答页 (ChatPage)

```
┌──────────────────────────────────────────────────┐
│  🧠 YashanDB 文档助手          [🌙] [⚙️ 设置]     │
├──────────┬───────────────────────────────────────┤
│ 分类筛选  │  💬 对话                               │
│          │                                       │
│ ☑ 产品概述│  👤 如何安装 YashanDB？                 │
│ ☑ SQL语句 │                                       │
│ ☑ 数据库  │  🤖 根据文档，YashanDB 支持以下安装方式: │
│ ☑ 性能调优│     1. CLI 命令行安装                    │
│ ☐ 开发指南│     2. GUI 图形界面安装                   │
│ ☐ 安全   │     3. Docker 容器安装                    │
│          │                                       │
│          │  📎 引用来源:                            │
│          │  ┌──────────────────────────────┐      │
│ 引擎选择  │  │ 📄 安装指南 > CLI安装  (0.91) │      │
│ 🔵 Llama │  │ "YashanDB 提供命令行安装方式  │      │
│ 🟢 Lang  │  │  通过 yasinstaller 工具..."   │      │
│ 📊 对比   │  └──────────────────────────────┘      │
│          │  ┌──────────────────────────────┐      │
│ 🕐 历史   │  │ 📄 安装指南 > Docker安装(0.87)│      │
│ · 安装问题 │  │ "支持 Docker 容器化部署..."  │      │
│ · SQL语法 │  └──────────────────────────────┘      │
│ · 备份恢复 │                                       │
│          │  [输入您的问题...               ] [发送]  │
└──────────┴───────────────────────────────────────┘
```

### 5.2 📄 文档管理页 (DocumentsPage)

- 文档列表（支持搜索/分类筛选/分页）
- 每个文档显示: 标题、分类、URL、chunks 数、状态
- 操作: 触发爬虫、重新索引、删除
- 统计面板: 总文档数/chunks 数/分类分布饼图

### 5.3 📊 对比页 (ComparePage)

- 左右并排: LlamaIndex vs LangChain
- 同一问题两个引擎同时回答
- 显示: 回答内容、检索来源、相似度分数、响应时间
- 批量评测: 预设测试问题集，一键跑分

---

## 六、项目目录结构

```
rag_test/
│
├── docs/                           # 📚 设计文档
│   └── design-spec.md              # 本文件
│
├── crawler/                        # 🕷️ 文档爬虫
│   ├── __init__.py
│   ├── yashandb_crawler.py         # 主爬虫逻辑
│   ├── html_parser.py              # HTML → Markdown 转换
│   └── sitemap_parser.py           # Sitemap 解析
│
├── raw_docs/                       # 📄 爬取的原始文档 (Markdown)
│   ├── Product-Overview/
│   ├── Product-Concepts/
│   ├── SQL-Guide/
│   ├── Database-Administration/
│   ├── Installation-and-Upgrade/
│   ├── Performance-Tuning/
│   └── ...
│
├── backend/                        # 🐍 FastAPI 后端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI 入口
│   │   ├── config.py               # 配置管理
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── chat.py             # 问答接口
│   │   │   ├── documents.py        # 文档管理
│   │   │   └── compare.py          # 对比评测
│   │   ├── engines/
│   │   │   ├── __init__.py
│   │   │   ├── base_engine.py      # 引擎基类
│   │   │   ├── llama_engine.py     # LlamaIndex 引擎
│   │   │   └── langchain_engine.py # LangChain 引擎
│   │   ├── ingestion/
│   │   │   ├── __init__.py
│   │   │   ├── loader.py           # 文档加载
│   │   │   ├── splitter.py         # Markdown 智能切分
│   │   │   └── embedding.py        # 通义千问 Embedding
│   │   ├── vectorstore/
│   │   │   ├── __init__.py
│   │   │   └── chroma_manager.py   # ChromaDB 管理
│   │   └── models/
│   │       ├── __init__.py
│   │       └── schemas.py          # Pydantic 模型
│   ├── tests/
│   │   ├── test_crawler.py
│   │   ├── test_ingestion.py
│   │   ├── test_llama_engine.py
│   │   └── test_langchain_engine.py
│   └── requirements.txt
│
├── frontend/                       # ⚛️ React 前端
│   ├── src/
│   │   ├── pages/
│   │   │   ├── ChatPage.tsx
│   │   │   ├── DocumentsPage.tsx
│   │   │   └── ComparePage.tsx
│   │   ├── components/
│   │   │   ├── ChatBubble.tsx
│   │   │   ├── SourceCard.tsx
│   │   │   ├── EngineToggle.tsx
│   │   │   ├── CategoryFilter.tsx
│   │   │   └── ScoreBadge.tsx
│   │   ├── hooks/
│   │   │   ├── useChat.ts
│   │   │   └── useDocuments.ts
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── lib/
│   │   │   └── utils.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── components.json             # shadcn/ui 配置
│   ├── tailwind.config.ts
│   ├── package.json
│   └── vite.config.ts
│
├── evaluation/                     # 📊 评测
│   ├── benchmark.py
│   └── test_questions.json
│
├── chroma_db_llamaindex/           # 向量数据库 (LlamaIndex)
├── chroma_db_langchain/            # 向量数据库 (LangChain)
│
├── scripts/
│   ├── ingest.py                   # 文档入库脚本
│   ├── crawl.py                    # 爬虫执行脚本
│   └── reset_db.py                 # 重置向量库
│
├── docker-compose.yml              # 一键启动
├── Dockerfile.backend
├── Dockerfile.frontend
├── .env.example
└── README.md
```

---

## 七、Docker 部署

```yaml
# docker-compose.yml
version: '3.8'
services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./chroma_db_llamaindex:/app/chroma_db_llamaindex
      - ./chroma_db_langchain:/app/chroma_db_langchain
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/status"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:80"
    depends_on:
      - backend
    environment:
      - VITE_API_URL=http://backend:8000
```

---

## 八、实施计划

| 阶段 | 时间 | 任务 | 产出 |
|------|------|------|------|
| **Phase 1** | 第 1 周 | 爬虫 + 文档入库 | 爬虫跑通、230 页文档入库 ChromaDB |
| **Phase 2** | 第 2 周 | 双 RAG 引擎 + API | FastAPI 全部接口可用 |
| **Phase 3** | 第 3 周 | React 前端 + Docker | 完整可演示系统 + README |

### Phase 1 细化

| 天 | 任务 |
|----|------|
| D1 | 爬虫: sitemap 解析 + HTML 提取 + Markdown 转换 |
| D2 | 切分: Markdown 感知切分 + metadata 注入 |
| D3 | Embedding: 通义千问 text-embedding-v3 接入 |
| D4 | ChromaDB: 向量入库 + 检索测试 |
| D5 | 调试: 验证检索效果、调整 chunk 参数 |

### Phase 2 细化

| 天 | 任务 |
|----|------|
| D1 | LlamaIndex 引擎: 基础 QA chain |
| D2 | LangChain 引擎: 基础 QA chain |
| D3 | 多轮对话 + 记忆功能 |
| D4 | 对比接口 + 评测脚本 |
| D5 | API 测试 + 错误处理 |

### Phase 3 细化

| 天 | 任务 |
|----|------|
| D1 | React 项目搭建 + shadcn/ui 配置 |
| D2 | ChatPage 对话界面 |
| D3 | DocumentsPage + ComparePage |
| D4 | Docker + docker-compose |
| D5 | README + 面试准备 |

---

## 九、面试亮点总结

1. **真实数据源** — 3115 页企业级数据库文档，不是玩具 demo
2. **双引擎对比** — 展示技术选型能力和深度理解
3. **完整链路** — 爬虫 → 清洗 → 切分 → Embedding → 向量检索 → LLM 问答
4. **智能切分** — Markdown 感知，不是简单字符截断
5. **可观测性** — 每个回答都带来源溯源和评分
6. **工程化** — Docker 一键部署、前后端分离、API 文档
7. **现代前端** — shadcn/ui + Tailwind，2026 最流行的技术选型

---

## 十、待确认问题

- [ ] Qwen Embedding API 是否需要额外开通？（还是 DashScope 账号直接用）
- [ ] 文档爬取频率？（一次性还是需要定期更新）
- [ ] 是否需要支持 PDF 上传功能？（用户上传自己的文档到知识库）
- [ ] 是否需要暗色模式？（演示效果更好）
- [ ] 向量数据库用本地 ChromaDB 还是需要服务端部署？

---

**请审阅以上设计方案，告诉我:**
1. 整体方向是否 OK？
2. 有哪些地方需要调整？
3. 确认后我开始建目录写代码！
