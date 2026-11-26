# -*- coding: utf-8 -*-
"""
RAG 引擎基类
定义双引擎的统一接口
"""

import time
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class RAGResult:
    """RAG 问答结果"""
    answer: str = ""
    sources: List[Dict] = field(default_factory=list)
    latency_ms: float = 0
    tokens_used: int = 0
    engine: str = ""


class BaseRAGEngine(ABC):
    """RAG 引擎基类"""

    def __init__(self, engine_name: str):
        self.engine_name = engine_name
        self._initialized = False

    @abstractmethod
    def initialize(self):
        """初始化引擎（加载模型、连接向量库等）"""
        pass

    @abstractmethod
    def query(
        self,
        question: str,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        session_id: str = "default"
    ) -> RAGResult:
        """
        执行 RAG 问答

        Args:
            question: 用户问题
            top_k: 检索文档数量
            category_filter: 分类过滤
            session_id: 会话 ID（多轮对话）

        Returns:
            RAGResult
        """
        pass

    @abstractmethod
    def clear_session(self, session_id: str):
        """清除会话历史"""
        pass

    def query_with_timing(self, *args, **kwargs) -> RAGResult:
        """带计时的查询"""
        start = time.time()
        result = self.query(*args, **kwargs)
        result.latency_ms = round((time.time() - start) * 1000, 2)
        result.engine = self.engine_name
        return result

    @property
    def is_initialized(self) -> bool:
        return self._initialized
