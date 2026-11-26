# -*- coding: utf-8 -*-
"""
LlamaIndex RAG 引擎
基于 LlamaIndex 的检索增强问答
"""

import os
from typing import List, Dict, Optional
from collections import defaultdict

from llama_index.core import (
    Settings,
    VectorStoreIndex,
    StorageContext,
    ChatPromptTemplate,
)
from llama_index.core.llms import ChatMessage, MessageRole
from llama_index.core.chat_engine import CondenseQuestionChatEngine
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.openai_like import OpenAILike

from backend.app.engines.base_engine import BaseRAGEngine, RAGResult
from backend.app.config import settings

import chromadb


class LlamaIndexEngine(BaseRAGEngine):
    """LlamaIndex RAG 引擎"""

    def __init__(self):
        super().__init__("llama_index")
        self._chat_engine = None
        self._index = None
        self._session_histories = defaultdict(list)

    def initialize(self):
        """初始化 LlamaIndex 引擎"""
        print("[LlamaIndex Engine] 初始化中...")

        # 配置 LLM
        llm = OpenAILike(
            model=settings.LLM_MODEL,
            api_base=settings.LLM_BASE_URL,
            api_key=settings.DASHSCOPE_API_KEY,
            is_chat_model=True,
            temperature=0.1,
            max_tokens=2048,
        )

        # 配置 Embedding
        # LlamaIndex 用 OpenAIEmbedding 兼容模式连接 DashScope
        embed_model = OpenAIEmbedding(
            model_name=settings.EMBEDDING_MODEL,
            api_base=settings.LLM_BASE_URL,
            api_key=settings.DASHSCOPE_API_KEY,
            embed_batch_size=25,
            dimensions=settings.EMBEDDING_DIMENSION,
        )

        # 全局 Settings
        Settings.llm = llm
        Settings.embed_model = embed_model
        Settings.chunk_size = settings.CHUNK_SIZE
        Settings.chunk_overlap = settings.CHUNK_OVERLAP

        # 连接 ChromaDB
        chroma_client = chromadb.PersistentClient(path=settings.CHROMA_DIR_LLAMAINDEX)

        try:
            chroma_collection = chroma_client.get_collection(settings.COLLECTION_NAME)
        except Exception:
            # collection 不存在，创建一个空的
            chroma_collection = chroma_client.create_collection(settings.COLLECTION_NAME)

        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)

        # 从向量库加载索引
        self._index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
        )

        # 创建 chat engine
        self._chat_engine = self._index.as_chat_engine(
            chat_mode="condense_question",
            similarity_top_k=settings.TOP_K,
            verbose=False,
        )

        self._initialized = True
        total = chroma_collection.count()
        print(f"[LlamaIndex Engine] ✅ 初始化完成 (向量库: {total} chunks)")

    def query(
        self,
        question: str,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        session_id: str = "default"
    ) -> RAGResult:
        """执行 LlamaIndex RAG 问答"""
        if not self._initialized:
            self.initialize()

        result = RAGResult(engine=self.engine_name)

        try:
            # 使用 retriever 获取文档
            retriever = self._index.as_retriever(similarity_top_k=top_k)
            nodes = retriever.retrieve(question)

            # 如果设置了分类过滤，重新检索
            if category_filter:
                from llama_index.core.postprocessor import MetadataReplacementPostProcessor
                filtered_nodes = [
                    node for node in nodes
                    if node.metadata.get("category") == category_filter
                ]
                if filtered_nodes:
                    nodes = filtered_nodes

            # 构建来源信息
            sources = []
            context_parts = []
            for i, node in enumerate(nodes):
                sources.append({
                    "content": node.text[:300] + "..." if len(node.text) > 300 else node.text,
                    "score": node.score if node.score else 0,
                    "title": node.metadata.get("title", ""),
                    "category": node.metadata.get("category", ""),
                    "section": node.metadata.get("section", ""),
                    "source_url": node.metadata.get("source_url", ""),
                })
                context_parts.append(node.text)

            # 构建 prompt 并调用 LLM
            context = "\n\n---\n\n".join(
                f"[文档 {i + 1}] (来源: {s['title']})\n{s['content']}"
                for i, s in enumerate(sources)
            )

            # 获取历史消息
            history = self._session_histories[session_id]

            messages = [
                ChatMessage(
                    role=MessageRole.SYSTEM,
                    content="""你是 YashanDB（崖山数据库）文档助手。
根据以下检索到的文档内容回答用户关于 YashanDB 的问题。

规则：
1. 只根据提供的文档内容回答，不要编造信息
2. 如果文档中没有相关信息，请明确告知用户
3. 回答要准确、简洁、有条理
4. 适当引用文档来源"""
                ),
            ]

            # 添加历史
            for msg in history[-10:]:
                messages.append(msg)

            # 添加当前问题
            messages.append(ChatMessage(
                role=MessageRole.USER,
                content=f"以下是检索到的相关文档内容：\n\n{context}\n\n---\n用户问题：{question}"
            ))

            # 调用 LLM
            response = Settings.llm.chat(messages)
            answer = response.message.content

            # 更新历史
            history.append(ChatMessage(role=MessageRole.USER, content=question))
            history.append(ChatMessage(role=MessageRole.ASSISTANT, content=answer))

            result.answer = answer
            result.sources = sources
            result.tokens_used = len(answer) // 2  # 粗略估算

        except Exception as e:
            result.answer = f"❌ LlamaIndex 引擎错误: {str(e)}"

        return result

    def clear_session(self, session_id: str):
        """清除会话历史"""
        if session_id in self._session_histories:
            self._session_histories[session_id].clear()
