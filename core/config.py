# -*- coding: utf-8 -*-
"""
CRM 系统核心配置
"""
import os
from pathlib import Path

# 项目根目录
BASE_DIR = Path(__file__).parent

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/data/crm.db")
DATABASE_ECHO = os.getenv("DATABASE_ECHO", "False").lower() == "true"

# 应用配置
APP_NAME = "CRM 客户关系管理系统"
APP_VERSION = "1.0.0"
APP_DEBUG = os.getenv("APP_DEBUG", "True").lower() == "true"

# 分页配置
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# 客户等级
CUSTOMER_LEVELS = {
    "normal": "普通客户",
    "important": "重要客户",
    "vip": "VIP 客户",
    "potential": "潜在客户"
}

# 客户类型
CUSTOMER_TYPES = {
    "personal": "个人",
    "company": "企业"
}

# 线索状态
LEAD_STATUS = {
    "new": "新建",
    "contacted": "已联系",
    "qualified": "已筛选",
    "converted": "已转化",
    "lost": "已流失"
}

# 商机阶段
OPPORTUNITY_STAGES = {
    "discovery": "需求发现",
    "proposal": "方案报价",
    "negotiation": "商务谈判",
    "closed_won": "成交",
    "closed_lost": "失败"
}

# 任务优先级
TASK_PRIORITIES = {
    "low": "低",
    "medium": "中",
    "high": "高",
    "urgent": "紧急"
}

# 任务状态
TASK_STATUS = {
    "pending": "待处理",
    "in_progress": "进行中",
    "completed": "已完成",
    "cancelled": "已取消"
}

# 营销活动类型
CAMPAIGN_TYPES = {
    "email": "邮件营销",
    "sms": "短信营销",
    "event": "线下活动",
    "webinar": "网络研讨会",
    "ads": "广告投放"
}

# 线索来源
LEAD_SOURCES = {
    "website": "官网",
    "referral": "推荐",
    "social": "社交媒体",
    "ads": "广告",
    "exhibition": "展会",
    "cold_call": "电话营销",
    "other": "其他"
}

# 销售漏斗阶段
SALES_FUNNEL = [
    "new",
    "contacted",
    "qualified",
    "proposal",
    "negotiation",
    "converted"
]
