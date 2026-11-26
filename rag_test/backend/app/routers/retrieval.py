# -*- coding: utf-8 -*-
"""
纯检索路由

不调用任何付费 LLM/Embedding API：本地 bge-small-zh 编码 + 余弦相似度，
用于在 DashScope 不可用时仍能验证「文档 → 切分 → 检索」的效果。
"""

import time

from fastapi import APIRouter, HTTPException

from backend.app.models.schemas import RetrieveRequest, RetrieveResponse, SourceDocument
from backend.app.retrieval import local_index

router = APIRouter()


@router.post("/retrieve", response_model=RetrieveResponse)
async def retrieve(body: RetrieveRequest):
    """只做向量检索，返回最相关的原文片段，不生成答案"""
    t0 = time.perf_counter()
    try:
        hits = local_index.search(
            body.query,
            top_k=body.top_k,
            category_filter=body.category_filter,
            mode=body.mode,
            rerank=body.rerank,
            expand=body.expand,
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"本地索引不可用: {e}")

    sources = [SourceDocument(**hit) for hit in hits]
    effective_rerank = local_index.RERANK_ENABLED if body.rerank is None else body.rerank
    return RetrieveResponse(
        query=body.query,
        sources=sources,
        latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        mode=body.mode,
        rerank=bool(effective_rerank),
    )


@router.get("/retrieve/stats")
async def retrieve_stats():
    """本地索引状态"""
    return local_index.stats()