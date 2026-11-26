# -*- coding: utf-8 -*-
"""
对比评测路由
双引擎对比 + 批量评测
"""

import json
import asyncio
from pathlib import Path
from fastapi import APIRouter, Request

from backend.app.models.schemas import (
    CompareRequest, CompareResponse, EngineResponse,
    SourceDocument, BenchmarkResult, BenchmarkSummary, BenchmarkQuestion
)
from backend.app.routers.chat import _get_engine

router = APIRouter()


@router.post("/compare/query", response_model=CompareResponse)
async def compare_query(request: Request, body: CompareRequest):
    """
    双引擎对比查询
    同一个问题同时发给 LlamaIndex 和 LangChain，对比结果
    """
    llama_engine = _get_engine(request, "llama_index")
    langchain_engine = _get_engine(request, "langchain")

    loop = asyncio.get_event_loop()

    # 并发执行
    llama_result, langchain_result = await asyncio.gather(
        loop.run_in_executor(
            None,
            lambda: llama_engine.query_with_timing(body.query, body.top_k)
        ),
        loop.run_in_executor(
            None,
            lambda: langchain_engine.query_with_timing(body.query, body.top_k)
        ),
    )

    def to_engine_response(r):
        sources = [
            SourceDocument(
                content=s.get("content", ""),
                score=s.get("score", 0),
                source_url=s.get("source_url", ""),
                title=s.get("title", ""),
                category=s.get("category", ""),
            )
            for s in r.sources
        ]
        return EngineResponse(
            answer=r.answer,
            sources=sources,
            latency_ms=r.latency_ms,
            tokens_used=r.tokens_used,
            engine=r.engine,
        )

    return CompareResponse(
        query=body.query,
        llama_index=to_engine_response(llama_result),
        langchain=to_engine_response(langchain_result),
    )


@router.post("/compare/benchmark", response_model=BenchmarkSummary)
async def run_benchmark(request: Request):
    """
    批量评测
    使用预设的测试问题集，对比两个引擎的表现
    """
    # 加载测试问题
    test_file = Path(__file__).parent.parent.parent.parent / "evaluation" / "test_questions.json"

    if test_file.exists():
        with open(test_file, "r", encoding="utf-8") as f:
            questions = [BenchmarkQuestion(**q) for q in json.load(f)]
    else:
        # 默认测试问题
        questions = [
            BenchmarkQuestion(question="YashanDB 是什么？", category="Product-Overview"),
            BenchmarkQuestion(question="YashanDB 支持哪些部署形态？", category="Product-Overview"),
            BenchmarkQuestion(question="如何用 SQL 创建表？", category="SQL-Statements"),
            BenchmarkQuestion(question="YashanDB 如何进行数据备份？", category="Database-Administration"),
            BenchmarkQuestion(question="YashanDB 支持哪些事务隔离级别？", category="Product-Concepts"),
            BenchmarkQuestion(question="如何安装 YashanDB？", category="Installation-and-Upgrade"),
            BenchmarkQuestion(question="YashanDB 支持哪些数据类型？", category="SQL-Statements"),
            BenchmarkQuestion(question="如何进行性能调优？", category="Performance-Tuning"),
            BenchmarkQuestion(question="YashanDB 的安全特性有哪些？", category="Product-Security"),
            BenchmarkQuestion(question="如何连接 YashanDB 数据库？", category="Development-Guide"),
        ]

    llama_engine = _get_engine(request, "llama_index")
    langchain_engine = _get_engine(request, "langchain")

    results = []
    loop = asyncio.get_event_loop()

    for q in questions:
        llama_result, langchain_result = await asyncio.gather(
            loop.run_in_executor(
                None,
                lambda: llama_engine.query_with_timing(q.question, top_k=5)
            ),
            loop.run_in_executor(
                None,
                lambda: langchain_engine.query_with_timing(q.question, top_k=5)
            ),
        )

        results.append(BenchmarkResult(
            question=q.question,
            llama_index_answer=llama_result.answer[:200],
            langchain_answer=langchain_result.answer[:200],
            llama_index_latency_ms=llama_result.latency_ms,
            langchain_latency_ms=langchain_result.latency_ms,
            llama_index_sources=len(llama_result.sources),
            langchain_sources=len(langchain_result.sources),
        ))

    # 汇总
    llama_avg_latency = sum(r.llama_index_latency_ms for r in results) / len(results) if results else 0
    langchain_avg_latency = sum(r.langchain_latency_ms for r in results) / len(results) if results else 0

    return BenchmarkSummary(
        total_questions=len(results),
        llama_index_avg_latency=round(llama_avg_latency, 2),
        langchain_avg_latency=round(langchain_avg_latency, 2),
        results=results,
    )
