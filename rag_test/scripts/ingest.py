# -*- coding: utf-8 -*-
"""
文档入库脚本
完整流水线: 加载文档 → 切分 → Embedding → 存入 ChromaDB
"""

import sys
import time
import argparse
from pathlib import Path

# 添加项目根目录到 path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.config import settings
from backend.app.ingestion.loader import MarkdownLoader
from backend.app.ingestion.splitter import MarkdownSplitter
from backend.app.ingestion.embedding import QwenEmbedding
from backend.app.vectorstore.chroma_manager import ChromaManager


def run_ingest(category_filter: str = None, clear_first: bool = False):
    """
    执行文档入库流水线

    Args:
        category_filter: 可选的分类过滤
        clear_first: 是否先清空向量库
    """
    print("=" * 60)
    print("📥 YashanDB 文档入库流水线")
    print("=" * 60)
    start_time = time.time()

    # 1. 加载文档
    print("\n📄 Step 1: 加载文档...")
    loader = MarkdownLoader(str(settings.RAW_DOCS_DIR))
    documents = loader.load(category_filter=category_filter)

    if not documents:
        print("❌ 没有找到文档，请先运行爬虫: python crawler/yashandb_crawler.py")
        return

    print(f"   加载了 {len(documents)} 个文档")

    # 2. 切分文档
    print("\n✂️  Step 2: 切分文档...")
    splitter = MarkdownSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(documents)
    print(f"   切分为 {len(chunks)} 个 chunks")

    if not chunks:
        print("❌ 切分结果为空")
        return

    # 3. 生成 Embedding
    print("\n🔢 Step 3: 生成 Embedding...")
    print(f"   模型: {settings.EMBEDDING_MODEL}")
    print(f"   维度: {settings.EMBEDDING_DIMENSION}")

    embedder = QwenEmbedding(
        model=settings.EMBEDDING_MODEL,
        api_key=settings.DASHSCOPE_API_KEY
    )

    texts = [chunk.content for chunk in chunks]
    embeddings = embedder.embed_texts(texts)
    print(f"   ✅ 生成了 {len(embeddings)} 个向量")

    # 4. 存入 ChromaDB
    print("\n💾 Step 4: 存入 ChromaDB...")
    print(f"   目录: {settings.CHROMA_DIR_LLAMAINDEX}")
    print(f"   Collection: {settings.COLLECTION_NAME}")

    # 两个引擎各存一份
    for engine_name, chroma_dir in [
        ("LlamaIndex", settings.CHROMA_DIR_LLAMAINDEX),
        ("LangChain", settings.CHROMA_DIR_LANGCHAIN)
    ]:
        print(f"\n   → 存储到 {engine_name} 向量库...")
        chroma = ChromaManager(
            persist_directory=chroma_dir,
            collection_name=settings.COLLECTION_NAME
        )

        if clear_first:
            chroma.clear()

        chroma.add_chunks(chunks, embeddings)

    # 5. 验证
    print("\n🔍 Step 5: 验证检索...")
    chroma = ChromaManager(
        persist_directory=settings.CHROMA_DIR_LLAMAINDEX,
        collection_name=settings.COLLECTION_NAME
    )
    stats = chroma.get_stats()
    print(f"   总 chunks: {stats['total_chunks']}")
    print(f"   分类: {stats['categories']}")

    # 简单检索测试
    test_query = "YashanDB 是什么"
    query_embedding = embedder.embed_query(test_query)
    results = chroma.search(query_embedding, top_k=3)

    print(f"\n   测试查询: '{test_query}'")
    for i, r in enumerate(results):
        print(f"   [{i + 1}] {r['title']} (score: {r['score']:.3f})")
        print(f"       {r['content'][:100]}...")

    # 6. 统计
    elapsed = time.time() - start_time
    print(f"\n{'=' * 60}")
    print(f"✅ 入库完成!")
    print(f"   耗时: {elapsed:.1f} 秒")
    print(f"   文档数: {len(documents)}")
    print(f"   Chunks 数: {len(chunks)}")
    print(f"   向量维度: {settings.EMBEDDING_DIMENSION}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YashanDB 文档入库")
    parser.add_argument("--category", type=str, default=None, help="按分类过滤")
    parser.add_argument("--clear", action="store_true", help="先清空向量库")
    args = parser.parse_args()

    run_ingest(category_filter=args.category, clear_first=args.clear)
