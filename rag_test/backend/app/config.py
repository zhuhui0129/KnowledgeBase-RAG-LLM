# -*- coding: utf-8 -*-
"""
配置管理
从 .env 文件和环境变量加载配置
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
_env_path = Path(__file__).parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    # 尝试从 .env.example 加载
    _example_path = Path(__file__).parent.parent.parent / ".env.example"
    if _example_path.exists():
        load_dotenv(_example_path)


class Settings:
    """全局配置"""

    # 通义千问 API
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")

    # LLM 配置
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen3-max")

    # 内网网关（Anthropic 兼容协议）：本地检索 + 网关生成，不需要 DashScope key
    GATEWAY_BASE_URL: str = os.getenv("GATEWAY_BASE_URL", "")
    GATEWAY_API_KEY: str = os.getenv("GATEWAY_API_KEY", "")
    GATEWAY_MODEL: str = os.getenv("GATEWAY_MODEL", "deepseek-v4.1-flash")
    GATEWAY_MAX_TOKENS: int = int(os.getenv("GATEWAY_MAX_TOKENS", "1024"))

    # Embedding 配置
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")
    EMBEDDING_DIMENSION: int = int(os.getenv("EMBEDDING_DIMENSION", "1024"))

    # ChromaDB 配置
    CHROMA_DIR_LLAMAINDEX: str = os.getenv("CHROMA_DIR_LLAMAINDEX", "./chroma_db_llamaindex")
    CHROMA_DIR_LANGCHAIN: str = os.getenv("CHROMA_DIR_LANGCHAIN", "./chroma_db_langchain")
    COLLECTION_NAME: str = "yashandb_docs"

    # RAG 参数
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))
    TOP_K: int = int(os.getenv("TOP_K", "5"))

    # FastAPI 服务
    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))

    # 爬虫配置
    CRAWL_DELAY: float = float(os.getenv("CRAWL_DELAY", "0.5"))
    CRAWL_BATCH_SIZE: int = int(os.getenv("CRAWL_BATCH_SIZE", "10"))
    DOC_BASE_URL: str = os.getenv("DOC_BASE_URL", "https://cod-doc.yasdb.com/yashandb/23.4alpha/zh")

    # 项目路径
    PROJECT_ROOT: Path = Path(__file__).parent.parent.parent
    RAW_DOCS_DIR: Path = PROJECT_ROOT / "raw_docs"


settings = Settings()
