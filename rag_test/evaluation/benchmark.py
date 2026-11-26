# -*- coding: utf-8 -*-
"""
评测脚本
批量测试 RAG 系统的问答效果
"""

import sys
import json
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.app.config import settings


def run_benchmark():
    """运行评测"""
    print("=" * 60)
    print("📊 YashanDB RAG 系统评测")
    print("=" * 60)

    # 加载测试问题
    test_file = Path(__file__).parent / "test_questions.json"
    with open(test_file, "r", encoding="utf-8") as f:
        questions = json.load(f)

    print(f"\n测试问题数: {len(questions)}")

    # 初始化引擎
    from backend.app.engines.llama_engine import LlamaIndexEngine
    from backend.app.engines.langchain_engine import LangChainEngine

    print("\n初始化 LlamaIndex 引擎...")
    llama = LlamaIndexEngine()
    llama.initialize()

    print("\n初始化 LangChain 引擎...")
    langchain = LangChainEngine()
    langchain.initialize()

    # 逐题测试
    results = []
    for i, q in enumerate(questions):
        print(f"\n{'='*40}")
        print(f"问题 {i+1}/{len(questions)}: {q['question']}")
        print(f"分类: {q.get('category', 'N/A')}")

        # LlamaIndex
        start = time.time()
        llama_result = llama.query(q["question"])
        llama_time = round((time.time() - start) * 1000, 2)

        # LangChain
        start = time.time()
        langchain_result = langchain.query(q["question"])
        langchain_time = round((time.time() - start) * 1000, 2)

        print(f"\n  🔵 LlamaIndex ({llama_time}ms):")
        print(f"     {llama_result.answer[:150]}...")
        print(f"     来源: {len(llama_result.sources)} 个文档")

        print(f"\n  🟢 LangChain ({langchain_time}ms):")
        print(f"     {langchain_result.answer[:150]}...")
        print(f"     来源: {len(langchain_result.sources)} 个文档")

        results.append({
            "question": q["question"],
            "category": q.get("category", ""),
            "llama_index": {
                "answer": llama_result.answer,
                "latency_ms": llama_time,
                "sources_count": len(llama_result.sources),
            },
            "langchain": {
                "answer": langchain_result.answer,
                "latency_ms": langchain_time,
                "sources_count": len(langchain_result.sources),
            }
        })

    # 汇总
    print(f"\n{'='*60}")
    print("📊 评测汇总")
    print(f"{'='*60}")

    llama_avg = sum(r["llama_index"]["latency_ms"] for r in results) / len(results)
    langchain_avg = sum(r["langchain"]["latency_ms"] for r in results) / len(results)
    llama_avg_sources = sum(r["llama_index"]["sources_count"] for r in results) / len(results)
    langchain_avg_sources = sum(r["langchain"]["sources_count"] for r in results) / len(results)

    print(f"\n  🔵 LlamaIndex:")
    print(f"     平均延迟: {llama_avg:.0f}ms")
    print(f"     平均来源数: {llama_avg_sources:.1f}")

    print(f"\n  🟢 LangChain:")
    print(f"     平均延迟: {langchain_avg:.0f}ms")
    print(f"     平均来源数: {langchain_avg_sources:.1f}")

    # 保存结果
    output_file = Path(__file__).parent / "benchmark_results.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "total_questions": len(results),
            "summary": {
                "llama_index_avg_latency_ms": round(llama_avg, 2),
                "langchain_avg_latency_ms": round(langchain_avg, 2),
                "llama_index_avg_sources": round(llama_avg_sources, 1),
                "langchain_avg_sources": round(langchain_avg_sources, 1),
            },
            "results": results
        }, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 结果已保存: {output_file}")


if __name__ == "__main__":
    run_benchmark()
