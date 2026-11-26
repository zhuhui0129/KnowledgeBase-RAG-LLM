# -*- coding: utf-8 -*-
"""
FastAPI 主入口
YashanDB 文档问答系统
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.routers import chat, documents, compare, retrieval


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化引擎
    print("\n🚀 YashanDB 文档问答系统启动中...")

    # 延迟导入和初始化引擎（避免启动时阻塞）
    app.state.engines = {}

    yield

    # 关闭时清理
    print("\n👋 系统关闭")


app = FastAPI(
    title="YashanDB 文档问答系统",
    description="基于 LlamaIndex + LangChain 双引擎的 RAG 知识库问答系统",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境请指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(chat.router, prefix="/api", tags=["问答"])
app.include_router(documents.router, prefix="/api", tags=["文档管理"])
app.include_router(compare.router, prefix="/api", tags=["对比评测"])
app.include_router(retrieval.router, prefix="/api", tags=["纯检索"])


@app.get("/api/status")
async def get_status():
    """系统状态"""
    from backend.app.vectorstore.chroma_manager import ChromaManager

    # 向量库状态
    try:
        chroma = ChromaManager(
            persist_directory=settings.CHROMA_DIR_LLAMAINDEX,
            collection_name=settings.COLLECTION_NAME
        )
        vs_stats = chroma.get_stats()
    except Exception:
        vs_stats = {"total_chunks": 0, "error": "向量库未初始化"}

    # 引擎状态
    engines_status = {}
    for name in ("llama_index", "langchain"):
        engine = app.state.engines.get(name)
        if engine:
            engines_status[name] = "ready" if engine.is_initialized else "initializing"
        else:
            engines_status[name] = "not_loaded"

    return {
        "vectorstore": vs_stats,
        "engines": engines_status,
        "llm": {
            "model": settings.LLM_MODEL,
            "embedding": settings.EMBEDDING_MODEL,
        },
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    return {
        "message": "YashanDB 文档问答系统 API",
        "docs": "/docs",
        "status": "/api/status"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=True
    )
