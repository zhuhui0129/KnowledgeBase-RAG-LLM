# -*- coding: utf-8 -*-
"""
问答路由
处理 RAG 问答请求
"""

from fastapi import APIRouter, Request, HTTPException
from backend.app.models.schemas import ChatRequest, ChatResponse, SourceDocument, EngineResponse

router = APIRouter()


def _get_engine(request: Request, engine_name: str):
    """获取或初始化引擎"""
    if engine_name not in request.app.state.engines:
        # 延迟初始化
        if engine_name == "llama_index":
            from backend.app.engines.llama_engine import LlamaIndexEngine
            engine = LlamaIndexEngine()
        elif engine_name == "langchain":
            from backend.app.engines.langchain_engine import LangChainEngine
            engine = LangChainEngine()
        elif engine_name == "gateway":
            from backend.app.engines.gateway_engine import GatewayEngine
            engine = GatewayEngine()
        else:
            raise HTTPException(status_code=400, detail=f"未知引擎: {engine_name}")

        engine.initialize()
        request.app.state.engines[engine_name] = engine

    return request.app.state.engines[engine_name]


def _build_response(query: str, rag_result, engine_name: str) -> ChatResponse:
    """构建统一响应"""
    sources = [
        SourceDocument(
            content=s.get("content", ""),
            score=s.get("score", 0),
            source_url=s.get("source_url", ""),
            title=s.get("title", ""),
            category=s.get("category", ""),
        )
        for s in rag_result.sources
    ]

    return ChatResponse(
        query=query,
        answer=rag_result.answer,
        sources=sources,
        latency_ms=rag_result.latency_ms,
        tokens_used=rag_result.tokens_used,
        engine=engine_name,
    )


def _is_engine_error(rag_result) -> bool:
    """引擎内部会把异常吞成 '❌ ...' 文案返回，这里识别出来走降级"""
    answer = getattr(rag_result, "answer", "") or ""
    return str(answer).startswith("❌") and not getattr(rag_result, "sources", None)


def _retrieval_fallback(query: str, top_k: int, category_filter, error: Exception) -> ChatResponse:
    """LLM/Embedding API 不可用时降级为纯检索，只返回相关原文片段"""
    import time

    t0 = time.perf_counter()
    hits = []
    try:
        from backend.app.retrieval import local_index

        hits = local_index.search(query, top_k=top_k, category_filter=category_filter)
    except Exception:
        pass

    return ChatResponse(
        query=query,
        answer="",
        sources=[SourceDocument(**hit) for hit in hits],
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        engine="retrieval_only",
        note=f"LLM 不可用（{str(error)[:200]}），已降级为纯检索，仅返回相关原文片段",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: Request, body: ChatRequest):
    """
    RAG 问答接口

    支持三种模式:
    - engine=llama_index: 只使用 LlamaIndex 引擎
    - engine=langchain: 只使用 LangChain 引擎
    - engine=both: 双引擎同时回答，返回对比结果

    LLM/Embedding API 不可用（如欠费）时自动降级为本地纯检索，answer 为空、sources 为原文片段。
    """
    try:
        return await _chat(request, body)
    except HTTPException:
        raise
    except Exception as e:
        return _retrieval_fallback(body.query, body.top_k, body.category_filter, e)


async def _chat(request: Request, body: ChatRequest) -> ChatResponse:
    if body.engine == "both":
        # 双引擎模式
        llama_engine = _get_engine(request, "llama_index")
        langchain_engine = _get_engine(request, "langchain")

        import asyncio
        loop = asyncio.get_event_loop()

        # 并发执行两个引擎
        llama_result, langchain_result = await asyncio.gather(
            loop.run_in_executor(
                None,
                lambda: llama_engine.query_with_timing(
                    body.query, body.top_k, body.category_filter, body.session_id
                )
            ),
            loop.run_in_executor(
                None,
                lambda: langchain_engine.query_with_timing(
                    body.query, body.top_k, body.category_filter, body.session_id
                )
            ),
        )

        # 构建双引擎响应
        llama_sources = [
            SourceDocument(**{k: v for k, v in s.items() if k in SourceDocument.model_fields})
            for s in llama_result.sources
        ]
        langchain_sources = [
            SourceDocument(**{k: v for k, v in s.items() if k in SourceDocument.model_fields})
            for s in langchain_result.sources
        ]

        # 两个引擎都失败（引擎内部会把异常吞成 "❌ ..." 文案）时降级
        if _is_engine_error(llama_result) and _is_engine_error(langchain_result):
            raise RuntimeError(str(llama_result.answer).lstrip("❌ "))

        return ChatResponse(
            query=body.query,
            answer=llama_result.answer,  # 默认取第一个引擎的回答
            sources=llama_sources,
            engine="both",
            llama_index_response=EngineResponse(
                answer=llama_result.answer,
                sources=llama_sources,
                latency_ms=llama_result.latency_ms,
                tokens_used=llama_result.tokens_used,
                engine="llama_index",
            ),
            langchain_response=EngineResponse(
                answer=langchain_result.answer,
                sources=langchain_sources,
                latency_ms=langchain_result.latency_ms,
                tokens_used=langchain_result.tokens_used,
                engine="langchain",
            ),
        )

    else:
        # 单引擎模式
        engine = _get_engine(request, body.engine)

        import asyncio
        loop = asyncio.get_event_loop()
        rag_result = await loop.run_in_executor(
            None,
            lambda: engine.query_with_timing(
                body.query, body.top_k, body.category_filter, body.session_id
            )
        )

        if _is_engine_error(rag_result):
            raise RuntimeError(str(rag_result.answer).lstrip("❌ "))

        return _build_response(body.query, rag_result, body.engine)


@router.post("/chat/clear/{session_id}")
async def clear_session(request: Request, session_id: str, engine: str = "both"):
    """清除会话历史"""
    engines_to_clear = (
        ["llama_index", "langchain"] if engine == "both" else [engine]
    )

    for name in engines_to_clear:
        if name in request.app.state.engines:
            request.app.state.engines[name].clear_session(session_id)

    return {"message": f"会话 {session_id} 已清除", "engine": engine}
