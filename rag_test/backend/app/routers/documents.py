# -*- coding: utf-8 -*-
"""
文档管理路由
处理文档爬取、列表、统计等操作
"""

import json
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, HTTPException

from backend.app.config import settings
from backend.app.models.schemas import DocumentInfo, DocumentListResponse, DocStatsResponse

router = APIRouter()


@router.get("/docs", response_model=DocumentListResponse)
async def list_documents(category: str = None, page: int = 1, page_size: int = 50):
    """获取文档列表"""
    metadata_file = settings.RAW_DOCS_DIR / "_metadata.json"

    if not metadata_file.exists():
        return DocumentListResponse(
            total=0,
            documents=[],
            categories={}
        )

    with open(metadata_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    pages = data.get("pages", [])

    # 分类过滤
    if category:
        pages = [p for p in pages if p.get("category") == category]

    # 统计分类
    from collections import Counter
    categories = dict(Counter(p.get("category", "unknown") for p in pages))

    # 分页
    total = len(pages)
    start = (page - 1) * page_size
    end = start + page_size
    page_items = pages[start:end]

    documents = [
        DocumentInfo(
            id=p.get("filename", ""),
            filename=p.get("filename", ""),
            title=p.get("title", ""),
            category=p.get("category", ""),
            source_url=p.get("url", ""),
            chunks_count=p.get("sections_count", 0),
            text_length=p.get("text_length", 0),
            crawl_time=p.get("crawl_time", ""),
        )
        for p in page_items
    ]

    return DocumentListResponse(
        total=total,
        documents=documents,
        categories=categories,
    )


@router.get("/docs/stats", response_model=DocStatsResponse)
async def get_doc_stats():
    """获取文档统计信息"""
    metadata_file = settings.RAW_DOCS_DIR / "_metadata.json"

    if not metadata_file.exists():
        return DocStatsResponse(
            total_documents=0,
            total_chunks=0,
            categories={},
        )

    with open(metadata_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    pages = data.get("pages", [])

    from collections import Counter
    categories = dict(Counter(p.get("category", "unknown") for p in pages))
    total_length = sum(p.get("text_length", 0) for p in pages)

    # 获取向量库中的 chunks 数
    total_chunks = 0
    try:
        from backend.app.vectorstore.chroma_manager import ChromaManager
        chroma = ChromaManager(
            persist_directory=settings.CHROMA_DIR_LLAMAINDEX,
            collection_name=settings.COLLECTION_NAME
        )
        stats = chroma.get_stats()
        total_chunks = stats["total_chunks"]
    except Exception:
        total_chunks = 0

    if not total_chunks:
        # 本地检索模式（gateway 引擎）不走 chroma，块数在 /tmp 的索引缓存里
        try:
            from backend.app.retrieval import local_index
            total_chunks = len(local_index.get_index()["metas"])
        except Exception:
            total_chunks = 0

    return DocStatsResponse(
        total_documents=len(pages),
        total_chunks=total_chunks,
        categories=categories,
        last_crawl_time=data.get("crawl_time"),
    )


@router.post("/docs/crawl")
async def trigger_crawl(background_tasks: BackgroundTasks, full: bool = False):
    """触发文档爬取"""
    from crawler.yashandb_crawler import run_crawl

    # 在后台执行爬取
    background_tasks.add_task(run_crawl, mvp_only=not full)

    return {
        "message": "爬取任务已启动",
        "mode": "full" if full else "mvp",
        "note": "爬取在后台执行，请稍后查看文档列表"
    }


@router.post("/docs/reindex")
async def trigger_reindex(background_tasks: BackgroundTasks):
    """触发重新索引"""
    from scripts.ingest import run_ingest

    background_tasks.add_task(run_ingest, clear_first=True)

    return {
        "message": "重建索引任务已启动",
        "note": "索引重建在后台执行，请稍后查看状态"
    }
