# -*- coding: utf-8 -*-
"""
线索服务层
"""
from typing import List, Optional
from models.lead import Lead
from core.config import LEAD_STATUS, LEAD_SOURCES


class LeadService:
    """线索服务"""

    @staticmethod
    def create_lead(name: str, email: str = "", phone: str = "",
                    company: str = "", source: str = "",
                    assigned_to: str = "", notes: str = "") -> Lead:
        """创建线索"""
        lead = Lead(
            name=name,
            email=email,
            phone=phone,
            company=company,
            source=source,
            assigned_to=assigned_to,
            notes=notes
        )
        lead.save()
        return lead

    @staticmethod
    def get_lead(id: int) -> Optional[Lead]:
        """获取线索"""
        return Lead.get_by_id(id)

    @staticmethod
    def update_lead(id: int, **kwargs) -> bool:
        """更新线索"""
        lead = Lead.get_by_id(id)
        if not lead:
            return False

        for key, value in kwargs.items():
            if hasattr(lead, key):
                setattr(lead, key, value)

        lead.save()
        return True

    @staticmethod
    def delete_lead(id: int) -> bool:
        """删除线索"""
        lead = Lead.get_by_id(id)
        if not lead:
            return False
        return lead.delete()

    @staticmethod
    def list_leads(page: int = 1, page_size: int = 20, status: str = "", keyword: str = "") -> List[Lead]:
        """获取线索列表"""
        return Lead.get_all(page, page_size, status, keyword)

    @staticmethod
    def get_lead_count(status: str = "", keyword: str = "") -> int:
        """获取线索数量"""
        return Lead.count(status, keyword)

    @staticmethod
    def get_lead_stats() -> dict:
        """获取线索统计"""
        from core.database import get_db
        db = get_db()

        # 按状态统计
        status_stats = Lead.get_by_status()

        # 按来源统计
        source_stats = {}
        for source, name in LEAD_SOURCES.items():
            row = db.fetch_one("SELECT COUNT(*) FROM leads WHERE source=?", (source,))
            source_stats[name] = row[0] if row else 0

        return {
            "total": Lead.count(),
            "by_status": {LEAD_STATUS.get(k, k): v for k, v in status_stats.items()},
            "by_source": source_stats
        }

    @staticmethod
    def convert_lead(lead_id: int, customer_data: dict) -> Optional[int]:
        """转化线索为客户"""
        from models.customer import Customer

        lead = Lead.get_by_id(lead_id)
        if not lead:
            return None

        # 创建客户
        customer = Customer(
            name=lead.name,
            email=lead.email,
            phone=lead.phone,
            company=lead.company
        )
        customer.save()

        # 更新线索状态
        lead.convert_to_customer(customer.id)

        return customer.id
