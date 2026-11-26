# -*- coding: utf-8 -*-
"""
ChromaDB 向量存储管理
负责文档向量化存储和检索
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import json


class ChromaManager:
    """
    ChromaDB 管理器

    管理向量数据库的 collection，提供文档存储和检索功能
    """

    def __init__(
        self,
        persist_directory: str,
        collection_name: str = "yashandb_docs",
        embedding_function=None
    ):
        """
        初始化 ChromaDB

        Args:
            persist_directory: 持久化目录
            collection_name: collection 名称
            embedding_function: 嵌入函数（可选，如果为 None 则使用预计算向量）
        """
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        # 创建 Chroma 客户端
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=ChromaSettings(anonymized_telemetry=False)
        )

        # 获取或创建 collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
        )

        self._embedding_function = embedding_function

    def add_chunks(self, chunks: list, embeddings: List[List[float]]):
        """
        添加文本块到向量库

        Args:
            chunks: TextChunk 列表
            embeddings: 对应的 Embedding 向量列表
        """
        if len(chunks) != len(embeddings):
            raise ValueError(f"chunks ({len(chunks)}) 和 embeddings ({len(embeddings)}) 数量不匹配")

        ids = []
        documents = []
        metadatas = []

        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            chunk_id = f"{chunk.metadata.get('filename', 'unknown')}_{chunk.metadata.get('chunk_index', i)}"
            ids.append(chunk_id)
            documents.append(chunk.content)
            metadatas.append({
                "title": chunk.metadata.get("title", ""),
                "category": chunk.metadata.get("category", ""),
                "section": chunk.metadata.get("section", ""),
                "source_url": chunk.metadata.get("source_url", ""),
                "source": chunk.metadata.get("source", ""),
                "chunk_index": chunk.metadata.get("chunk_index", i),
                "total_chunks": chunk.metadata.get("total_chunks", 1),
            })

        # 批量添加（ChromaDB 单次最多 5000 条）
        batch_size = 500
        for start in range(0, len(ids), batch_size):
            end = start + batch_size
            self.collection.add(
                ids=ids[start:end],
                documents=documents[start:end],
                embeddings=embeddings[start:end],
                metadatas=metadatas[start:end]
            )

        print(f"💾 已存入 ChromaDB: {len(chunks)} 个 chunks → {self.persist_directory}")

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        category_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        向量检索

        Args:
            query_embedding: 查询向量
            top_k: 返回结果数量
            category_filter: 可选的分类过滤

        Returns:
            检索结果列表
        """
        where_filter = None
        if category_filter:
            where_filter = {"category": category_filter}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        # 转换为统一格式
        search_results = []
        if results and results["documents"]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            ):
                # ChromaDB cosine distance: 0 = 完全相同, 2 = 完全不同
                # 转换为相似度分数: 1 - distance
                score = max(0, 1 - dist)

                search_results.append({
                    "content": doc,
                    "score": score,
                    "title": meta.get("title", ""),
                    "category": meta.get("category", ""),
                    "section": meta.get("section", ""),
                    "source_url": meta.get("source_url", ""),
                })

        return search_results

    def get_stats(self) -> Dict:
        """获取向量库统计信息"""
        count = self.collection.count()

        # 统计分类
        category_counts = {}
        if count > 0:
            # 获取所有 metadata
            all_data = self.collection.get(include=["metadatas"])
            for meta in all_data.get("metadatas", []):
                cat = meta.get("category", "unknown")
                category_counts[cat] = category_counts.get(cat, 0) + 1

        return {
            "total_chunks": count,
            "collection_name": self.collection_name,
            "persist_directory": str(self.persist_directory),
            "categories": category_counts
        }

    def clear(self):
        """清空向量库"""
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        print(f"🗑️  已清空 collection: {self.collection_name}")

    def delete_by_category(self, category: str):
        """删除指定分类的所有文档"""
        self.collection.delete(where={"category": category})
        print(f"🗑️  已删除分类: {category}")
