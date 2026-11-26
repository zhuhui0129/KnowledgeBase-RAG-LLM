# -*- coding: utf-8 -*-
"""
LangChain RAG 引擎
基于 LangChain 的检索增强问答
"""

import os
from typing import List, Dict, Optional
from collections import defaultdict

from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage

from backend.app.engines.base_engine import BaseRAGEngine, RAGResult
from backend.app.config import settings


# RAG Prompt 模板
RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """你是 YashanDB（崖山数据库）文档助手。
根据以下检索到的文档内容回答用户关于 YashanDB 的问题。

规则：
1. 只根据提供的文档内容回答，不要编造信息
2. 如果文档中没有相关信息，请明确告知用户
3. 回答要准确、简洁、有条理
4. 适当引用文档来源（如："根据《xxx》文档..."）"""),
    MessagesPlaceholder(variable_name="history", optional=True),
    ("human", """以下是检索到的相关文档内容：

{context}

---
用户问题：{question}

请根据上述文档内容回答问题："""),
])


class LangChainEngine(BaseRAGEngine):
    """LangChain RAG 引擎"""

    def __init__(self):
        super().__init__("langchain")
        self._llm = None
        self._vectorstore = None
        self._retriever = None
        self._session_store = defaultdict(InMemoryChatMessageHistory)

    def initialize(self):
        """初始化 LangChain 引擎"""
        print("[LangChain Engine] 初始化中...")

        # 初始化 LLM
        self._llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            base_url=settings.LLM_BASE_URL,
            api_key=settings.DASHSCOPE_API_KEY,
            temperature=0.1,
            max_tokens=2048,
        )

        # 初始化向量库（使用 DashScope embedding）
        from backend.app.ingestion.embedding import LangChainQwenEmbedding
        embeddings = LangChainQwenEmbedding(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.DASHSCOPE_API_KEY
        )

        self._vectorstore = Chroma(
            persist_directory=settings.CHROMA_DIR_LANGCHAIN,
            collection_name=settings.COLLECTION_NAME,
            embedding_function=embeddings,
        )

        # 创建 retriever（使用 MMR 增加多样性）
        self._retriever = self._vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": settings.TOP_K,
                "fetch_k": settings.TOP_K * 2,  # MMR 候选数量
                "lambda_mult": 0.5,  # 多样性参数
            }
        )

        self._initialized = True
        total = self._vectorstore._collection.count()
        print(f"[LangChain Engine] ✅ 初始化完成 (向量库: {total} chunks)")

    def query(
        self,
        question: str,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        session_id: str = "default"
    ) -> RAGResult:
        """执行 LangChain RAG 问答"""
        if not self._initialized:
            self.initialize()

        result = RAGResult(engine=self.engine_name)

        try:
            # 1. 检索相关文档
            search_kwargs = {"k": top_k, "fetch_k": top_k * 2}
            if category_filter:
                search_kwargs["filter"] = {"category": category_filter}

            retriever = self._vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs=search_kwargs
            )
            docs = retriever.invoke(question)

            # 2. 构建来源信息
            sources = []
            context_parts = []
            for i, doc in enumerate(docs):
                score = 1.0 - (doc.metadata.get("distance", 0) if "distance" in doc.metadata else 0)
                sources.append({
                    "content": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
                    "score": score,
                    "title": doc.metadata.get("title", ""),
                    "category": doc.metadata.get("category", ""),
                    "section": doc.metadata.get("section", ""),
                    "source_url": doc.metadata.get("source_url", ""),
                })
                context_parts.append(f"[文档 {i + 1}] (来源: {doc.metadata.get('title', 'N/A')})\n{doc.page_content}")

            context = "\n\n---\n\n".join(context_parts)

            # 3. 获取历史对话
            history = self._session_store[session_id]
            history_messages = history.messages[-10:]  # 保留最近 5 轮对话

            # 4. 构建并执行 chain
            prompt = RAG_PROMPT.format_messages(
                context=context,
                question=question,
                history=history_messages
            )

            response = self._llm.invoke(prompt)
            answer = response.content

            # 5. 更新历史
            history.add_user_message(question)
            history.add_ai_message(answer)

            result.answer = answer
            result.sources = sources
            result.tokens_used = response.usage_metadata.get("total_tokens", 0) if hasattr(response, "usage_metadata") and response.usage_metadata else 0

        except Exception as e:
            result.answer = f"❌ LangChain 引擎错误: {str(e)}"

        return result

    def clear_session(self, session_id: str):
        """清除会话历史"""
        if session_id in self._session_store:
            self._session_store[session_id].clear()
