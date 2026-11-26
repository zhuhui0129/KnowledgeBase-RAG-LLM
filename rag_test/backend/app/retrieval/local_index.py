# -*- coding: utf-8 -*-
"""
本地检索索引（不依赖付费 API）

两条召回链路 + 加权分数融合 + 可选 cross-encoder 重排：
- 向量召回: fastembed + BAAI/bge-small-zh-v1.5（CPU，512 维）
- 关键词召回: BM25（jieba 分词，索引文本 = 标题 + 正文）
- 重排: BAAI/bge-reranker-v2-m3-int8（ONNX INT8，多语言），对融合后的前 5 条重新打分（默认关闭）

向量索引缓存到 /tmp/rag_bge_cache.pkl，BM25 分词结果缓存到 /tmp/rag_bm25_cache.pkl，
首次构建约 1~2 分钟。重排模型不可用（未下载/网络不通）时自动退化为纯融合排序。
"""

import hashlib
import os
import pickle
import re
import threading
from pathlib import Path
from typing import List, Optional

import numpy as np

from backend.app.config import settings
from backend.app.ingestion.loader import MarkdownLoader
from backend.app.ingestion.splitter import MarkdownSplitter

MODEL_NAME = os.getenv("RAG_EMBED_MODEL", "BAAI/bge-small-zh-v1.5")
_MODEL_SLUG = re.sub(r"[^A-Za-z0-9]+", "_", MODEL_NAME)
VECTOR_CACHE = Path(f"/tmp/rag_vectors_{_MODEL_SLUG}.pkl")
BM25_CACHE = Path("/tmp/rag_bm25_cache.pkl")  # 分词/BM25 与向量模型无关，换模型可复用
DOC_VECTOR_CACHE = Path(f"/tmp/rag_doc_vectors_{_MODEL_SLUG}.pkl")
BM25_WEIGHT = 0.5  # 融合权重；在 18 条评测集上 0.4~0.6 差异不大，0.5 兼顾自然语言与标识符查询

# 父文档通道：每个文档用「标题 + 开头若干字」再算一路向量，
# 解决「某块正文没有出现关键词、但整篇文档就是讲这个」时召回不进来的问题。
# 0.15 在 18 条评测集上 Hit@1 10→11、MRR 0.733→0.761；再加大就会把标识符查询挤掉。
DOC_WEIGHT = 0.15
DOC_SUMMARY_CHARS = 500

# 标题/文件名命中：查询词出现在文档标题或文件名里（YAC、AUTOTRACE 这类缩写）
# 是很强的判据——正文里可能一次都不出现（YAC 页面写的是“崖山集群管理 YCS”）。
TITLE_WEIGHT = 0.2

# 标题词在标题库里出现得太普遍（如几百个标题都带 YashanDB）就不算有效命中
TITLE_DF_MAX = 0.05

# 单篇文档最多保留多少块：Error-Codes 这种全量参考页一篇就有 2588 块（占全库 19%），
# 会把索引和 BM25 的平均长度都带偏。超限时按等距抽样保留。
MAX_CHUNKS_PER_DOC = int(os.getenv("RAG_MAX_CHUNKS_PER_DOC", "40"))

# 编码批大小。jina-v2-base-zh 上下文 8k，按默认批 256 padding 后会把内存打爆（实测 7.3GB 被 OOM kill），
# 换大模型时用 RAG_EMBED_BATCH=4 之类的小批量建索引。
EMBED_BATCH = int(os.getenv("RAG_EMBED_BATCH", "8"))

# 只有标题没有正文的碎块（如「# 备份与恢复」）不参与召回，否则会白占一个名次
MIN_CHUNK_CHARS = 20

# 目录页/容器页：VuePress 的 00Xxx、Concept-Index 之类页面正文几乎全是子页链接+摘要，
# 关键词密度极高，会把真正讲这个主题的正文页挤下去。
# 正文页的链接字符占比中位数约 11%，目录页普遍 44% 以上，0.35 能把两类分开。
HUB_LINK_RATIO = 0.35
HUB_MIN_CHARS = 200  # 太短的页不判，避免误杀

# 索引构建规则（过滤/加词）改了要 +1，否则会继续读旧缓存
INDEX_VERSION = 4

RERANK_MODEL = "BAAI/bge-reranker-v2-m3-int8"
# 默认关闭：加了父文档通道后重排反而把 Hit@1 从 11 拉回 10，且单次多 3.3s。
# RAG_RERANK=1 可开启（5 条候选 ~3.3s/次）。
RERANK_ENABLED = os.getenv("RAG_RERANK", "0") == "1"
RERANK_RECALL = 5    # 送进 cross-encoder 的候选条数；5 条 ~3.3s/次，只重排不丢结果，10 条 ~8.4s 且会挤掉正确条目
RERANK_DOC_CHARS = 800  # 每条候选截断长度，控制 CPU 耗时

VALID_MODES = ("hybrid", "vector", "bm25")

# 可重入：get_bm25() 持锁后会继续调 get_index()，普通 Lock 会自锁死
_lock = threading.RLock()
_index = None
_model = None
_bm25 = None
_bm25_tokens = None
_doc_index = None
_reranker = None
_rerank_failed = False
_title_df_cache: Optional[tuple] = None


def _load_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding

        _model = TextEmbedding(model_name=MODEL_NAME)
    return _model


def _corpus_signature() -> str:
    """语料指纹（路径 + 大小 + mtime + 索引版本），文档重爬/增删/规则变更后让三个缓存自动失效"""
    root = Path(settings.RAW_DOCS_DIR)
    h = hashlib.sha1(f"v{INDEX_VERSION}\n".encode())
    for p in sorted(root.rglob("*.md")):
        st = p.stat()
        h.update(f"{p.relative_to(root)}|{st.st_size}|{int(st.st_mtime)}\n".encode())
    return h.hexdigest()


def _slug_words(meta: dict) -> str:
    """把文件名拆成词：00YAC-Infrastructure → "YAC Infrastructure"

    缩写往往只出现在标题/文件名里（YAC 正文写成「崖山集群管理 YCS」），
    不补进去纯 BM25 永远匹配不到。
    """
    url = meta.get("source_url") or meta.get("source") or ""
    stem = Path(url).stem if url else ""
    words = []
    for w in re.split(r"[^A-Za-z0-9]+", stem):
        w = re.sub(r"^\d+", "", w)  # 00YAC → YAC，否则分词永远是 "00yac" 匹配不上
        if w and not w.isdigit():
            words.append(w)
    return " ".join(words)


def _is_hub_doc(text: str) -> bool:
    """正文大部分是 [子页](链接) 的目录页，不进入索引"""
    n = len(text)
    if n < HUB_MIN_CHARS:
        return False
    links = sum(len(m) for m in re.findall(r"\[[^\]]*\]\([^)]*\)", text))
    return links / n > HUB_LINK_RATIO


def _cap_chunks_per_doc(chunks: list) -> list:
    """单篇块数超限时等距抽样，避免一篇巨型参考页占满索引"""
    by_doc = {}
    for c in chunks:
        key = c.metadata.get("source_url") or c.metadata.get("source") or id(c)
        by_doc.setdefault(key, []).append(c)

    kept = []
    trimmed = 0
    for items in by_doc.values():
        if len(items) > MAX_CHUNKS_PER_DOC:
            picks = np.linspace(0, len(items) - 1, MAX_CHUNKS_PER_DOC).round().astype(int)
            kept.extend(items[i] for i in picks)
            trimmed += 1
        else:
            kept.extend(items)
    if trimmed:
        print(f"✂️  {trimmed} 篇文档块数超过 {MAX_CHUNKS_PER_DOC}，已等距抽样: {len(chunks)} → {len(kept)} 块")
    return kept


def _tokenize(text: str) -> List[str]:
    """jieba 搜索模式分词，保留英文/数字，去掉空白与标点"""
    import jieba

    tokens = []
    for tok in jieba.lcut_for_search(text.lower()):
        tok = tok.strip()
        if not tok or re.fullmatch(r"[\W_]+", tok):
            continue
        tokens.append(tok)
    return tokens


STOPWORDS = set(
    "的 了 是 什么 怎么 如何 哪些 哪 有 用 和 与 在 中 我 你 它 这 那 吗 呢 一下 介绍 说明 方法 使用 作用".split()
)

# 中文提问 vs 英文文档标题/文件名：文档标题是 CREATE TABLE / BACKUP DATABASE，
# 用户问「如何创建表」时 BM25 只能命中「表」这本堆表空间页面。
# 只映射「动词+对象」的语句级短语（对应一条 SQL 语句名），不用 表/索引 这类泛化名词——
# 它们在评测集上会把「创建分区表」「创建索引」带偏。
TERM_ALIASES = {
    "创建表空间": "CREATE TABLESPACE",
    "创建存储过程": "CREATE PROCEDURE",
    "创建触发器": "CREATE TRIGGER",
    "创建物化视图": "CREATE MATERIALIZED VIEW",
    "创建序列": "CREATE SEQUENCE",
    "创建索引": "CREATE INDEX",
    "创建用户": "CREATE USER",
    "创建视图": "CREATE VIEW",
    "创建表": "CREATE TABLE",
    "建表": "CREATE TABLE",
    "修改用户": "ALTER USER",
    "修改表": "ALTER TABLE",
    "删除用户": "DROP USER",
    "删除表": "DROP TABLE",
    "备份数据库": "BACKUP DATABASE",
    "恢复数据库": "RECOVER DATABASE",
    "物化视图": "MATERIALIZED VIEW",
    "执行计划": "EXECUTION PLAN",
    "统计信息": "STATISTICS",
    "归档日志": "ARCHIVE LOG",
    "主键": "PRIMARY KEY",
    "外键": "FOREIGN KEY",
}


# 术语扩展只作用于向量和 BM25；标题通道加英文会让 CREATE/INDEX 这类词命中一片标题，反而变差
EXPAND_CHANNELS = ("vector", "bm25")


def expand_query(query: str) -> str:
    """把命中的中文术语追加英文关键词（长词优先，避免 表 把 表空间 提前截走）"""
    extra = []
    for term in sorted(TERM_ALIASES, key=len, reverse=True):
        if term in query and TERM_ALIASES[term] not in extra:
            extra.append(TERM_ALIASES[term])
    return f"{query} {' '.join(extra)}" if extra else query


def content_terms(query: str) -> List[str]:
    """去掉停用词和单字后的实词

    「YashanDB 是什么？」只剩一个实词 → 泛问，向量区分度低；
    「如何创建分区表？」有 创建/分区/分区表 → 具体问题。
    """
    return [t for t in _tokenize(query) if t not in STOPWORDS and len(t) > 1]


_df_cache: Optional[dict] = None


def _term_df() -> dict:
    """每个词出现在多少个块里，用来判断查询词有没有区分度"""
    global _df_cache
    if _df_cache is not None:
        return _df_cache
    tokens = _bm25_tokens or []
    df = {}
    for doc in tokens:
        for term in set(doc):
            df[term] = df.get(term, 0) + 1
    _df_cache = df
    return _df_cache


def is_vague_query(query: str, max_df_ratio: float = 0.2) -> bool:
    """查询词在语料里普遍出现（如「YashanDB」）时视为泛问

    这类问题的向量分数整体挤在一起，排序基本靠噪声，交给调用方做查询改写。
    """
    terms = content_terms(query)
    if not terms:
        return True
    df = _term_df()
    total = max(len(_bm25_tokens or []), 1)
    return all(df.get(t, 0) / total > max_df_ratio for t in terms)


# ---------------------------------------------------------------- 向量索引


def _build_vector_index() -> dict:
    documents = MarkdownLoader(str(settings.RAW_DOCS_DIR)).load()
    hub = [d for d in documents if _is_hub_doc(d.page_content)]
    if hub:
        documents = [d for d in documents if not _is_hub_doc(d.page_content)]
        print(f"🚫 跳过 {len(hub)} 个目录页（正文以子页链接为主）: {', '.join(Path(d.metadata.get('source_url') or d.metadata.get('source', '')).name for d in hub[:8])} ...")
    chunks = MarkdownSplitter(
        chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP
    ).split_documents(documents)
    chunks = _cap_chunks_per_doc(chunks)
    if not chunks:
        return {"texts": [], "metas": [], "vectors": np.zeros((0, 768), dtype="float32")}

    vectors = np.array(
        list(_load_model().embed([c.content for c in chunks], batch_size=EMBED_BATCH)), dtype="float32"
    )
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12

    payload = {
        "texts": [c.content for c in chunks],
        "metas": [c.metadata for c in chunks],
        "vectors": vectors,
        "signature": _corpus_signature(),
    }
    with open(VECTOR_CACHE, "wb") as f:
        pickle.dump(payload, f)
    return payload


def get_index() -> dict:
    """懒加载向量索引；首次调用时构建并落盘缓存"""
    global _index
    if _index is not None:
        return _index
    with _lock:
        if _index is None:
            if VECTOR_CACHE.exists():
                with open(VECTOR_CACHE, "rb") as f:
                    cached = pickle.load(f)
                # 语料变过（重爬/增删）就重建，否则会一直用旧向量
                if cached.get("signature") == _corpus_signature():
                    _index = cached
                else:
                    print(f"⚠️  语料已变化，重建向量索引: {VECTOR_CACHE}")
            if _index is None:
                _index = _build_vector_index()
    return _index


# ---------------------------------------------------------------- 父文档向量


def _build_doc_index() -> dict:
    """按文档聚合：标题 + 开头若干字算一条向量，块通过 chunk_to_doc 共享文档分"""
    index = get_index()
    metas = index["metas"]

    groups = {}
    for i, meta in enumerate(metas):
        key = meta.get("source_url") or meta.get("source") or meta.get("filename") or str(i)
        groups.setdefault(key, []).append(i)

    docs = []
    chunk_to_doc = np.zeros(len(metas), dtype=int)
    for doc_id, ids in enumerate(groups.values()):
        title = metas[ids[0]].get("title", "")
        slug = _slug_words(metas[ids[0]])
        body = " ".join(index["texts"][i] for i in ids[:2])[:DOC_SUMMARY_CHARS]
        docs.append(f"{title} {slug} {body}")
        for i in ids:
            chunk_to_doc[i] = doc_id

    vectors = np.array(list(_load_model().embed(docs, batch_size=EMBED_BATCH)), dtype="float32")
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12

    payload = {"vectors": vectors, "chunk_to_doc": chunk_to_doc, "docs": docs, "signature": _corpus_signature()}
    with open(DOC_VECTOR_CACHE, "wb") as f:
        pickle.dump(payload, f)
    return payload


def get_doc_index() -> dict:
    global _doc_index
    if _doc_index is not None:
        return _doc_index
    with _lock:
        if _doc_index is None:
            if DOC_VECTOR_CACHE.exists():
                with open(DOC_VECTOR_CACHE, "rb") as f:
                    cached = pickle.load(f)
                # 文档有增删/内容变化时缓存失效
                if (
                    len(cached.get("chunk_to_doc", [])) == len(get_index()["metas"])
                    and cached.get("signature") == _corpus_signature()
                ):
                    _doc_index = cached
            if _doc_index is None:
                _doc_index = _build_doc_index()
    return _doc_index


def _doc_scores(query: str, q_vec: Optional[np.ndarray] = None) -> np.ndarray:
    """返回每个块所属文档的余弦分（同一文档的块分数相同）"""
    doc_index = get_doc_index()
    if q_vec is None:
        q_vec = _embed_query(query)
    return (doc_index["vectors"] @ q_vec)[doc_index["chunk_to_doc"]]


# ---------------------------------------------------------------- BM25 索引


def _build_bm25():
    """标题 + 正文分词后建 BM25；分词结果落盘，避免每次重启都重新切词"""
    global _bm25, _bm25_tokens
    from rank_bm25 import BM25Okapi

    index = get_index()
    texts = index["texts"]
    if not texts:
        _bm25_tokens = []
        _bm25 = None
        return

    if BM25_CACHE.exists():
        with open(BM25_CACHE, "rb") as f:
            cached = pickle.load(f)
        if cached.get("count") == len(texts) and cached.get("signature") == _corpus_signature():
            _bm25_tokens = cached["tokens"]
            _bm25 = BM25Okapi(_bm25_tokens)
            return

    # 标题 + 文件名 + 正文分词后建 BM25：问「如何创建分区表」时标题里的「分区」权重更有效，
    # 文件名里的缩写（YAC / AUTOTRACE）是正文里没有的强信号
    docs = [
        f"{_slug_words(m)} {m.get('title', '')} {m.get('section', '')} {t}"
        for t, m in zip(texts, index["metas"])
    ]
    tokens = [_tokenize(d) for d in docs]
    with open(BM25_CACHE, "wb") as f:
        pickle.dump({"count": len(texts), "tokens": tokens, "signature": _corpus_signature()}, f)

    _bm25_tokens = tokens
    _bm25 = BM25Okapi(tokens)


def get_bm25():
    if _bm25 is None:
        with _lock:
            if _bm25 is None:
                _build_bm25()
    return _bm25


# ---------------------------------------------------------------- cross-encoder 重排

_rerank_lock = threading.Lock()


def get_reranker():
    """懒加载重排模型；不可用时只告警一次并退化为融合排序"""
    global _reranker, _rerank_failed
    if _reranker is not None or _rerank_failed:
        return _reranker
    with _lock:
        if _reranker is None and not _rerank_failed:
            try:
                from fastembed.rerank.cross_encoder import TextCrossEncoder

                _reranker = TextCrossEncoder(model_name=RERANK_MODEL)
            except Exception as e:
                _rerank_failed = True
                print(f"⚠️  重排模型 {RERANK_MODEL} 不可用，退化为融合排序: {e}")
    return _reranker


def _rerank(query: str, doc_ids: List[int], index: dict, top_k: int) -> List[int]:
    reranker = get_reranker()
    if reranker is None or not doc_ids:
        return doc_ids[:top_k]

    docs = [index["texts"][i][:RERANK_DOC_CHARS] for i in doc_ids]
    try:
        # onnx session 并发调用不安全，串行化
        with _rerank_lock:
            scores = list(reranker.rerank(query, docs))
    except Exception as e:
        print(f"⚠️  重排失败，使用融合排序: {e}")
        return doc_ids[:top_k]

    order = sorted(range(len(doc_ids)), key=lambda j: -scores[j])
    return [doc_ids[j] for j in order[:top_k]]


# ---------------------------------------------------------------- 召回与融合


def _vector_ranking(cos: np.ndarray, candidate_ids: np.ndarray) -> List[int]:
    scores = cos[candidate_ids]
    order = np.argsort(-scores)
    return [int(candidate_ids[i]) for i in order]


def _bm25_ranking(query: str, candidate_ids: np.ndarray) -> List[int]:
    bm25 = get_bm25()
    if bm25 is None:
        return []
    scores = bm25.get_scores(_tokenize(query))
    masked = np.full(len(scores), -np.inf, dtype="float32")
    masked[candidate_ids] = scores[candidate_ids]
    order = np.argsort(-masked)
    return [int(i) for i in order if np.isfinite(masked[i])]


def _minmax(x: np.ndarray) -> np.ndarray:
    lo, hi = float(np.min(x)), float(np.max(x))
    return (x - lo) / (hi - lo + 1e-9)


def _fuse_scores(
    cos: np.ndarray,
    bm25_scores: np.ndarray,
    bm25_weight: float,
    doc_cos: Optional[np.ndarray] = None,
    doc_weight: float = 0.0,
    title_scores: Optional[np.ndarray] = None,
    title_weight: float = 0.0,
) -> np.ndarray:
    """加权分数融合：各路 min-max 归一化后加权求和

    比 RRF 更稳：BM25 命中精确标识符（AUTOTRACE / ANALYZE TABLE 等）时得分会明显冒尖，
    能顶上来；纯自然语言提问时两路分数接近，语义向量的排序基本保持不变。

    doc_weight > 0 时先按父文档分数加权块分数，让「整篇讲这个」的文档里的块整体上浮。
    title_scores 是 0~1 的命中比例（查询词出现在标题/文件名里的占比），不再归一化。
    """
    chunk_score = _minmax(cos)
    if doc_cos is not None and doc_weight > 0:
        chunk_score = (1 - doc_weight) * chunk_score + doc_weight * _minmax(doc_cos)
    if title_scores is None:
        title_weight = 0.0
    fused = (1 - bm25_weight - title_weight) * chunk_score + bm25_weight * _minmax(bm25_scores)
    if title_weight > 0:
        fused = fused + title_weight * title_scores
    return fused


def _title_df() -> dict:
    """标题/文件名词的文档频率（每篇文档只算一次）"""
    global _title_df_cache
    if _title_df_cache is not None:
        return _title_df_cache
    df = {}
    seen = set()
    for meta in get_index()["metas"]:
        key = meta.get("source_url") or meta.get("source") or "-"
        if key in seen:
            continue
        seen.add(key)
        for term in set(_tokenize(f"{meta.get('title', '')} {_slug_words(meta)}")):
            df[term] = df.get(term, 0) + 1
    _title_df_cache = (df, max(len(seen), 1))
    return _title_df_cache


def _title_scores(query: str, index: dict, candidate_ids: np.ndarray) -> Optional[np.ndarray]:
    """每个块的文档标题/文件名命中了多少查询实词（0~1）

    只统计「有区分度」的词：像 YashanDB 这种出现在几百个标题里的词，
    命中它并不能说明这篇文档就是答案。
    """
    terms = content_terms(query)
    if not terms:
        return None
    df, total_docs = _title_df()
    terms = [t for t in terms if df.get(t, 0) / total_docs <= TITLE_DF_MAX]
    if not terms:
        return None

    per_doc = {}
    scores = np.zeros(len(candidate_ids), dtype="float32")
    for pos, i in enumerate(candidate_ids):
        meta = index["metas"][int(i)]
        key = meta.get("source_url") or meta.get("source") or int(i)
        hit = per_doc.get(key)
        if hit is None:
            tokens = set(_tokenize(f"{meta.get('title', '')} {_slug_words(meta)}"))
            hit = sum(1 for term in terms if term in tokens) / len(terms)
            per_doc[key] = hit
        scores[pos] = hit
    return scores


def _embed_query(query: str) -> np.ndarray:
    q = np.array(list(_load_model().query_embed([query])), dtype="float32")[0]
    return q / (np.linalg.norm(q) + 1e-12)


def _cosine_scores(query: str) -> np.ndarray:
    return get_index()["vectors"] @ _embed_query(query)


def search(
    query: str,
    top_k: int = 5,
    category_filter: Optional[str] = None,
    mode: str = "hybrid",
    rerank: Optional[bool] = None,
    expand: bool = False,
) -> List[dict]:
    """返回与 SourceDocument 字段对齐的检索结果

    mode:
        hybrid — 向量 + 父文档 + BM25 分数融合（默认）
        vector — 只看块级语义相似度
        bm25   — 只看关键词
    rerank:
        是否用 cross-encoder 对召回结果重排；None 表示按 RAG_RERANK 环境变量（默认开）
    expand:
        是否把命中块的前后相邻块一起返回，给 LLM 更完整的上下文
    """
    if mode not in VALID_MODES:
        mode = "hybrid"
    use_rerank = RERANK_ENABLED if rerank is None else rerank

    index = get_index()
    if not index["texts"]:
        return []

    candidate_ids = np.arange(len(index["texts"]))
    if category_filter:
        candidate_ids = np.array(
            [i for i in candidate_ids if index["metas"][i].get("category") == category_filter],
            dtype=int,
        )
        if candidate_ids.size == 0:
            return []

    # 中文术语追加英文关键词后再去匹配（文档标题多为英文）
    expanded = expand_query(query)
    vec_text = expanded if "vector" in EXPAND_CHANNELS else query
    kw_text = expanded if "bm25" in EXPAND_CHANNELS else query
    title_text = expanded if "title" in EXPAND_CHANNELS else query
    q_vec = _embed_query(vec_text)
    cos = index["vectors"] @ q_vec
    recall_n = max(top_k, RERANK_RECALL) if use_rerank else top_k

    if mode == "vector":
        ranked = _vector_ranking(cos, candidate_ids)
    elif mode == "bm25":
        ranked = _bm25_ranking(kw_text, candidate_ids)
    else:
        bm25 = get_bm25()
        if bm25 is None:
            ranked = _vector_ranking(cos, candidate_ids)
        else:
            bm25_scores = bm25.get_scores(_tokenize(kw_text))
            doc_cos = _doc_scores(kw_text, q_vec)[candidate_ids] if DOC_WEIGHT > 0 else None
            title_scores = (
                _title_scores(title_text, index, candidate_ids) if TITLE_WEIGHT > 0 else None
            )
            fused = _fuse_scores(
                cos[candidate_ids],
                bm25_scores[candidate_ids],
                BM25_WEIGHT,
                doc_cos=doc_cos,
                doc_weight=DOC_WEIGHT,
                title_scores=title_scores,
                title_weight=TITLE_WEIGHT,
            )
            order = np.argsort(-fused)
            ranked = [int(candidate_ids[i]) for i in order]

    # 排序之后才剔掉「只有标题」的壳子块：不动融合归一化，只让它们不占返回名额
    ranked = [i for i in ranked if len(index["texts"][i].strip()) >= MIN_CHUNK_CHARS][:recall_n]

    if use_rerank:
        ranked = _rerank(query, ranked, index, top_k)
    else:
        ranked = ranked[:top_k]

    contents = _expand_contents(ranked, index) if expand else {i: index["texts"][i] for i in ranked}

    results = []
    for idx in ranked:
        meta = index["metas"][idx]
        results.append(
            {
                "content": contents[idx],
                "score": round(float(cos[idx]), 4),  # 展示用语义相似度
                "source_url": meta.get("source_url", ""),
                "title": meta.get("title", ""),
                "category": meta.get("category", ""),
            }
        )
    return results


def _expand_contents(ranked: List[int], index: dict, window: int = 1) -> dict:
    """把命中块的左右相邻块拼进它的 content，给 LLM 更完整的上下文"""
    by_doc = {}
    for i, meta in enumerate(index["metas"]):
        by_doc.setdefault(meta.get("source_url") or meta.get("source"), []).append(
            (meta.get("chunk_index", i), i)
        )
    for items in by_doc.values():
        items.sort()

    pos = {}
    for key, items in by_doc.items():
        for order, (_, idx) in enumerate(items):
            pos[idx] = (key, order)

    contents = {}
    used = set()
    for idx in ranked:
        key, order = pos[idx]
        items = by_doc[key]
        picked = [index["texts"][idx]]  # 命中块本体一定保留
        used.add(idx)
        for j in range(max(0, order - window), min(len(items), order + window + 1)):
            if j == order:
                continue
            neighbor = items[j][1]
            if neighbor in used:  # 别的命中已经带进来过，避免重复
                continue
            used.add(neighbor)
            picked.append(index["texts"][neighbor])
        contents[idx] = "\n\n".join(picked)
    return contents


def stats() -> dict:
    index = get_index()
    get_bm25()
    doc_index = get_doc_index() if DOC_WEIGHT > 0 else None
    reranker = get_reranker() if RERANK_ENABLED else None
    return {
        "chunks": len(index["texts"]),
        "dimension": int(index["vectors"].shape[1]) if len(index["texts"]) else 0,
        "vector_model": MODEL_NAME,
        "bm25_docs": len(_bm25_tokens) if _bm25_tokens else 0,
        "bm25_weight": BM25_WEIGHT,
        "doc_weight": DOC_WEIGHT,
        "doc_summaries": len(doc_index["docs"]) if doc_index else 0,
        "rerank": (RERANK_MODEL if reranker is not None else "unavailable") if RERANK_ENABLED else "disabled",
        "modes": list(VALID_MODES),
    }