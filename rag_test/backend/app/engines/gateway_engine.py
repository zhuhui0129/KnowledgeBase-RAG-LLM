# -*- coding: utf-8 -*-
"""
内网网关 LLM 引擎

检索走本地索引（fastembed + BM25 混合 + rerank），生成走内网 Anthropic 兼容网关，
不依赖 DashScope：本地没有可用 key 时也能生成答案。

网关协议：POST {GATEWAY_BASE_URL}/v1/messages
    headers: x-api-key, anthropic-version: 2023-06-01
    模型会先输出 thinking 块，只有 type=="text" 的块才是正文，max_tokens 给小了会只剩思考。
"""

import threading
from typing import Dict, List, Optional

import requests

from backend.app.config import settings
from backend.app.engines.base_engine import BaseRAGEngine, RAGResult

ANTHROPIC_VERSION = "2023-06-01"
MAX_HISTORY_TURNS = 3  # 保留最近 3 轮问答
SOURCE_CHARS = 2000  # 每条资料截断长度；检索侧已做相邻块扩展，截太狠会把扩展内容切掉

SYSTEM_PROMPT = (
    "你是 YashanDB 官方文档助手。只依据用户消息中给出的【资料】回答，"
    "不要编造资料里没有的内容。回答用中文，尽量简洁、分点，"
    "并在相关句子后用 [编号] 标注来源。资料不足时直接说明「文档中没有找到相关内容」。"
)

REWRITE_SYSTEM = (
    "你是检索助手。把用户的问题改写成一行适合检索 YashanDB 文档的中文关键词，"
    "保留专有名词和术语，用空格分隔，不要解释、不要标点、不要换行。"
)


class GatewayEngine(BaseRAGEngine):
    """本地检索 + 内网网关生成"""

    def __init__(self):
        super().__init__("gateway")
        self._history: Dict[str, List[dict]] = {}
        self._lock = threading.Lock()
        self._session: Optional[requests.Session] = None

    def initialize(self):
        self._session = requests.Session()
        self._initialized = True

    # ------------------------------------------------------------ 网关调用

    def _call_llm(self, messages: List[dict], system: str = SYSTEM_PROMPT, max_tokens: Optional[int] = None) -> dict:
        if not settings.GATEWAY_BASE_URL or not settings.GATEWAY_API_KEY:
            raise RuntimeError("未配置 GATEWAY_BASE_URL / GATEWAY_API_KEY")

        url = settings.GATEWAY_BASE_URL.rstrip("/") + "/v1/messages"
        max_tokens = max_tokens or settings.GATEWAY_MAX_TOKENS
        payload = {
            "model": settings.GATEWAY_MODEL,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }
        resp = (self._session or requests).post(
            url,
            json=payload,
            headers={
                "x-api-key": settings.GATEWAY_API_KEY,
                "anthropic-version": ANTHROPIC_VERSION,
                "Content-Type": "application/json",
            },
            timeout=120,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"网关返回 {resp.status_code}: {resp.text[:300]}")

        body = resp.json()
        answer = "".join(
            block.get("text", "")
            for block in body.get("content", [])
            if block.get("type") == "text"
        ).strip()
        if not answer:
            raise RuntimeError(
                f"网关未返回正文（stop_reason={body.get('stop_reason')}，"
                f"max_tokens={max_tokens} 可能被 thinking 占满）"
            )
        usage = body.get("usage") or {}
        return {
            "answer": answer,
            # thinking 的 token 也算进去了，输出 token 才是真正的正文成本
            "tokens": int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0)),
        }

    def _search_query(self, question: str) -> str:
        """泛问先让模型改写成检索关键词；改写失败就用原问题"""
        from backend.app.retrieval.local_index import is_vague_query

        if not is_vague_query(question):
            return question
        try:
            # 改写只要几十个 token 正文，但模型会先 thinking，给 512 才够
            rewritten = self._call_llm(
                [{"role": "user", "content": question}],
                system=REWRITE_SYSTEM,
                max_tokens=512,
            )["answer"].strip().replace("\n", " ")
        except Exception as e:
            print(f"⚠️  查询改写失败，使用原问题: {e}")
            return question
        return rewritten[:120] or question

    # ------------------------------------------------------------ 检索 + 生成

    @staticmethod
    def _build_prompt(question: str, hits: List[dict]) -> str:
        blocks = []
        for i, hit in enumerate(hits, 1):
            title = hit.get("title") or hit.get("source_url", "")
            # 带上文档路径：缩写往往只出现在文件名里（YAC-Deployment → 共享集群部署）
            url = hit.get("source_url", "")
            blocks.append(f"【资料 {i}】{title}（{url}）\n{hit.get('content', '')[:SOURCE_CHARS]}")
        return "【资料】\n" + "\n\n".join(blocks) + f"\n\n【问题】{question}"

    def query(
        self,
        question: str,
        top_k: int = 5,
        category_filter: Optional[str] = None,
        session_id: str = "default",
    ) -> RAGResult:
        from backend.app.retrieval import local_index

        search_query = self._search_query(question)
        hits = local_index.search(
            search_query, top_k=top_k, category_filter=category_filter, expand=True
        )

        with self._lock:
            history = self._history.setdefault(session_id, [])

        messages = history + [{"role": "user", "content": self._build_prompt(question, hits)}]
        result = self._call_llm(messages)

        with self._lock:
            history.extend(
                [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": result["answer"]},
                ]
            )
            # 只保留最近几轮，避免 prompt 无限增长
            del history[:-MAX_HISTORY_TURNS * 2]

        return RAGResult(
            answer=result["answer"],
            sources=hits,
            tokens_used=result["tokens"],
            engine=self.engine_name,
        )

    def clear_session(self, session_id: str):
        with self._lock:
            self._history.pop(session_id, None)