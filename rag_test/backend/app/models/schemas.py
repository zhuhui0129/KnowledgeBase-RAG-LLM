# -*- coding: utf-8 -*-
"""
Pydantic 数据模型
定义 API 请求/响应的数据结构
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime


# ============================================================
# 问答相关
# ============================================================

class ChatRequest(BaseModel):
    """问答请求"""
    query: str = Field(..., description="用户问题")
    engine: Literal["llama_index", "langchain", "both", "gateway"] = Field(
        default="gateway",
        description="使用的 RAG 引擎；gateway=本地检索 + 内网网关 LLM"
    )
    session_id: str = Field(default="default", description="会话 ID，用于多轮对话")
    top_k: int = Field(default=5, description="检索的文档数量")
    category_filter: Optional[str] = Field(default=None, description="按分类过滤")


class SourceDocument(BaseModel):
    """来源文档"""
    content: str = Field(..., description="文档片段内容")
    score: float = Field(..., description="相似度分数")
    source_url: str = Field(default="", description="原始 URL")
    title: str = Field(default="", description="文档标题")
    category: str = Field(default="", description="文档分类")


class EngineResponse(BaseModel):
    """单个引擎的问答响应"""
    answer: str = Field(..., description="回答内容")
    sources: List[SourceDocument] = Field(default_factory=list, description="来源文档")
    latency_ms: float = Field(default=0, description="响应耗时（毫秒）")
    tokens_used: int = Field(default=0, description="消耗的 token 数")
    engine: str = Field(default="", description="引擎名称")


class ChatResponse(BaseModel):
    """问答响应"""
    query: str
    answer: str = ""
    sources: List[SourceDocument] = []
    latency_ms: float = 0
    tokens_used: int = 0
    engine: str = ""
    note: Optional[str] = Field(default=None, description="降级/告警说明，如 LLM 不可用")
    # 双引擎对比时使用
    llama_index_response: Optional[EngineResponse] = None
    langchain_response: Optional[EngineResponse] = None


class RetrieveRequest(BaseModel):
    """纯检索请求（不调用 LLM）"""
    query: str = Field(..., description="检索词")
    top_k: int = Field(default=5, description="返回条数")
    category_filter: Optional[str] = Field(default=None, description="按分类过滤")
    mode: Literal["hybrid", "vector", "bm25"] = Field(
        default="hybrid", description="hybrid=向量+BM25 分数融合, vector=纯语义, bm25=纯关键词"
    )
    rerank: Optional[bool] = Field(
        default=None, description="是否用 cross-encoder 重排；缺省按服务端配置（默认关闭）"
    )
    expand: bool = Field(default=False, description="是否把命中块的相邻块一起返回")


class RetrieveResponse(BaseModel):
    """纯检索响应"""
    query: str
    sources: List[SourceDocument] = []
    latency_ms: float = 0
    engine: str = "local_bge"
    mode: str = "hybrid"
    rerank: bool = False


# ============================================================
# 文档管理相关
# ============================================================

class DocumentInfo(BaseModel):
    """文档信息"""
    id: str
    filename: str
    title: str
    category: str
    source_url: str
    chunks_count: int = 0
    text_length: int = 0
    crawl_time: str = ""


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    total: int
    documents: List[DocumentInfo]
    categories: dict = {}


class DocStatsResponse(BaseModel):
    """文档统计信息"""
    total_documents: int
    total_chunks: int
    categories: dict
    last_crawl_time: Optional[str] = None


# ============================================================
# 对比评测相关
# ============================================================

class CompareRequest(BaseModel):
    """对比请求"""
    query: str
    top_k: int = Field(default=5)


class CompareResponse(BaseModel):
    """对比响应"""
    query: str
    llama_index: EngineResponse
    langchain: EngineResponse


class BenchmarkQuestion(BaseModel):
    """评测问题"""
    question: str
    expected_keywords: List[str] = []
    category: str = ""


class BenchmarkResult(BaseModel):
    """评测结果"""
    question: str
    llama_index_answer: str
    langchain_answer: str
    llama_index_latency_ms: float
    langchain_latency_ms: float
    llama_index_sources: int
    langchain_sources: int


class BenchmarkSummary(BaseModel):
    """评测汇总"""
    total_questions: int
    llama_index_avg_latency: float
    langchain_avg_latency: float
    results: List[BenchmarkResult]


# ============================================================
# 系统状态
# ============================================================

class SystemStatus(BaseModel):
    """系统状态"""
    vectorstore: dict
    engines: dict
    llm: dict
    version: str = "1.0.0"
