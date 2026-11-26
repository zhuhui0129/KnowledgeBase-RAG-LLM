# -*- coding: utf-8 -*-
"""
通义千问 Embedding 封装
支持 DashScope text-embedding-v3 模型
"""

import os
import time
from typing import List
from dashscope import TextEmbedding


class QwenEmbedding:
    """
    通义千问 Embedding 封装

    使用 DashScope API 的 text-embedding-v3 模型
    """

    def __init__(self, model: str = "text-embedding-v3", api_key: str = None):
        self.model = model
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY", "")
        if not self.api_key:
            raise ValueError("请设置 DASHSCOPE_API_KEY 环境变量或传入 api_key 参数")

    def embed_texts(self, texts: List[str], batch_size: int = 10) -> List[List[float]]:
        """
        批量生成文本 Embedding

        Args:
            texts: 文本列表
            batch_size: 每批大小（当前 DashScope 限制单批 <= 10 条）

        Returns:
            Embedding 向量列表
        """
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            try:
                response = TextEmbedding.call(
                    model=self.model,
                    input=batch,
                    api_key=self.api_key,
                    dimension=1024,  # text-embedding-v3 维度
                )

                if response.status_code == 200:
                    embeddings = [item["embedding"] for item in response.output["embeddings"]]
                    all_embeddings.extend(embeddings)
                else:
                    raise RuntimeError(f"Embedding API 错误: {response.code} - {response.message}")

            except Exception as e:
                print(f"⚠️  Embedding 批次 {i // batch_size} 失败: {e}")
                # 重试一次
                time.sleep(2)
                try:
                    response = TextEmbedding.call(
                        model=self.model,
                        input=batch,
                        api_key=self.api_key,
                        dimension=1024,
                    )
                    if response.status_code == 200:
                        embeddings = [item["embedding"] for item in response.output["embeddings"]]
                        all_embeddings.extend(embeddings)
                    else:
                        raise RuntimeError(f"重试失败: {response.code}")
                except Exception as retry_e:
                    # 零向量会让检索结果完全失真，宁可失败也不要静默入库垃圾数据
                    raise RuntimeError(
                        f"Embedding 批次 {i // batch_size} 重试仍失败（batch_size={len(batch)}）: {retry_e}"
                    ) from retry_e

            # 请求间隔
            time.sleep(0.1)

        return all_embeddings

    def embed_query(self, text: str) -> List[float]:
        """
        生成单条查询文本的 Embedding

        Args:
            text: 查询文本

        Returns:
            Embedding 向量
        """
        embeddings = self.embed_texts([text], batch_size=1)
        return embeddings[0] if embeddings else [0.0] * 1024


class LangChainQwenEmbedding:
    """
    LangChain 兼容的 Qwen Embedding

    包装 QwenEmbedding 为 LangChain 的 Embeddings 接口
    """

    def __init__(self, model: str = "text-embedding-v3", api_key: str = None):
        self._qwen = QwenEmbedding(model=model, api_key=api_key)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """LangChain 接口: 嵌入文档"""
        return self._qwen.embed_texts(texts)

    def embed_query(self, text: str) -> List[float]:
        """LangChain 接口: 嵌入查询"""
        return self._qwen.embed_query(text)


if __name__ == "__main__":
    # 测试
    import sys
    sys.path.insert(0, str(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))
    from backend.app.config import settings

    emb = QwenEmbedding(model=settings.EMBEDDING_MODEL, api_key=settings.DASHSCOPE_API_KEY)

    test_texts = [
        "YashanDB 是深圳计算科学研究院自主研发设计的新型数据库管理系统",
        "YashanDB 支持单机部署、共享存储集群部署和分布式集群部署三种形态",
        "CREATE TABLE 语句用于在数据库中创建新表"
    ]

    print("正在生成 Embedding...")
    embeddings = emb.embed_texts(test_texts)
    print(f"✅ 生成了 {len(embeddings)} 个向量，维度: {len(embeddings[0])}")

    # 计算相似度
    import numpy as np
    for i in range(len(test_texts)):
        for j in range(i + 1, len(test_texts)):
            sim = np.dot(embeddings[i], embeddings[j]) / (
                np.linalg.norm(embeddings[i]) * np.linalg.norm(embeddings[j])
            )
            print(f"  [{i}] vs [{j}]: 相似度 = {sim:.4f}")
