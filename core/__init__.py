# -*- coding: utf-8 -*-
"""
核心模块
"""
from core.config import (
    APP_NAME,
    APP_VERSION,
    CUSTOMER_LEVELS,
    CUSTOMER_TYPES,
    LEAD_STATUS,
    OPPORTUNITY_STAGES,
    TASK_PRIORITIES,
    TASK_STATUS,
    CAMPAIGN_TYPES,
    LEAD_SOURCES,
)
from core.database import Database, get_db

__all__ = [
    "APP_NAME",
    "APP_VERSION",
    "CUSTOMER_LEVELS",
    "CUSTOMER_TYPES",
    "LEAD_STATUS",
    "OPPORTUNITY_STAGES",
    "TASK_PRIORITIES",
    "TASK_STATUS",
    "CAMPAIGN_TYPES",
    "LEAD_SOURCES",
    "Database",
    "get_db",
]
