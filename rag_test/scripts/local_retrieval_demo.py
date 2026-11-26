# -*- coding: utf-8 -*-
"""
本地检索 Demo（不依赖任何付费 API）

用 fastembed + BAAI/bge-small-zh-v1.5 在 CPU 上为 raw_docs 生成向量，
用余弦相似度做检索，验证「文档 → 切分 → 向量 → 检索」链路的效果。
向量会缓存到 /tmp/rag_bge_cache.pkl，重复运行不再重新编码。

用法:
    .venv/bin/python scripts/local_retrieval_demo.py
"""

import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.config import settings
from backend.app.ingestion.loader import MarkdownLoader
from backend.app.ingestion.splitter import MarkdownSplitter

CACHE_FILE = Path("/tmp/rag_bge_cache.pkl")
MODEL_NAME = "BAAI/bge-small-zh-v1.5"  # 中文小模型，512 维，约 95MB


def build_index():
    """文档 → 切分 → 向量，结果缓存到本地"""
    if CACHE_FILE.exists():
        with open(CACHE_FILE, "rb") as f:
            return pickle.load(f)

    from fastembed import TextEmbedding

    documents = MarkdownLoader(str(settings.RAW_DOCS_DIR)).load()
    chunks = MarkdownSplitter(
        chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP
    ).split_documents(documents)
    print(f"文档 {len(documents)} 篇 → {len(chunks)} 个 chunks")

    t0 = time.time()
    model = TextEmbedding(model_name=MODEL_NAME)
    vectors = np.array(list(model.embed([c.content for c in chunks])), dtype="float32")
    print(f"本地编码完成: {vectors.shape}，耗时 {time.time() - t0:.1f}s")

    # 归一化，后续点积即余弦相似度
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12

    payload = {
        "texts": [c.content for c in chunks],
        "metas": [c.metadata for c in chunks],
        "vectors": vectors,
    }
    with open(CACHE_FILE, "wb") as f:
        pickle.dump(payload, f)
    return payload


def search(index, query, top_k=5):
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL_NAME)
    q = np.array(list(model.query_embed([query])), dtype="float32")[0]
    q /= np.linalg.norm(q) + 1e-12
    scores = index["vectors"] @ q
    idx = np.argsort(-scores)[:top_k]
    return [(float(scores[i]), index["texts"][i], index["metas"][i]) for i in idx]


def main():
    index = build_index()
    print(f"索引: {len(index['texts'])} chunks, 维度 {index['vectors'].shape[1]}\n")

    queries = [
        "YashanDB 支持哪些部署形态？",
        "如何创建分区表？",
        "归档日志满了怎么处理？",
        "事务隔离级别有哪些？",
        "如何查看表空间的使用率？",
    ]
    for q in queries:
        print("=" * 70)
        print(f"❓ {q}")
        for rank, (score, text, meta) in enumerate(search(index, q), 1):
            snippet = " ".join(text.split())[:110]
            print(f"  [{rank}] {score:.3f}  {meta.get('title', '')} ({meta.get('category', '')})")
            print(f"      {snippet}...")
        print()


if __name__ == "__main__":
    main()