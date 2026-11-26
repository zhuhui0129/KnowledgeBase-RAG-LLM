# -*- coding: utf-8 -*-
"""
工具函数
"""
from datetime import datetime, date
from typing import Any


def format_currency(amount: float) -> str:
    """格式化货币"""
    return f"¥{amount:,.2f}"


def format_date(date_obj: datetime | date | str) -> str:
    """格式化日期"""
    if isinstance(date_obj, datetime):
        return date_obj.strftime("%Y-%m-%d")
    elif isinstance(date_obj, date):
        return date_obj.strftime("%Y-%m-%d")
    elif isinstance(date_obj, str):
        return date_obj
    return ""


def format_datetime(datetime_obj: datetime | str) -> str:
    """格式化日期时间"""
    if isinstance(datetime_obj, datetime):
        return datetime_obj.strftime("%Y-%m-%d %H:%M:%S")
    elif isinstance(datetime_obj, str):
        return datetime_obj
    return ""


def parse_date(date_str: str) -> date | None:
    """解析日期字符串"""
    if not date_str:
        return None

    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        return None


def truncate_text(text: str, max_length: int = 50) -> str:
    """截断文本"""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


__all__ = [
    "format_currency",
    "format_date",
    "format_datetime",
    "parse_date",
    "truncate_text",
]
