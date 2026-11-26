# -*- coding: utf-8 -*-
"""
客户服务层
"""
from typing import List, Optional
from models.customer import Customer
from core.config import CUSTOMER_LEVELS, CUSTOMER_TYPES


class CustomerService:
    """客户服务"""

    @staticmethod
    def create_customer(name: str, email: str = "", phone: str = "",
                        company: str = "", type: str = "personal",
                        level: str = "normal", industry: str = "",
                        address: str = "", notes: str = "") -> Customer:
        """创建客户"""
        customer = Customer(
            name=name,
            email=email,
            phone=phone,
            company=company,
            type=type,
            level=level,
            industry=industry,
            address=address,
            notes=notes
        )
        customer.save()
        return customer

    @staticmethod
    def get_customer(id: int) -> Optional[Customer]:
        """获取客户"""
        return Customer.get_by_id(id)

    @staticmethod
    def update_customer(id: int, **kwargs) -> bool:
        """更新客户"""
        customer = Customer.get_by_id(id)
        if not customer:
            return False

        for key, value in kwargs.items():
            if hasattr(customer, key):
                setattr(customer, key, value)

        customer.save()
        return True

    @staticmethod
    def delete_customer(id: int) -> bool:
        """删除客户"""
        customer = Customer.get_by_id(id)
        if not customer:
            return False
        return customer.delete()

    @staticmethod
    def list_customers(page: int = 1, page_size: int = 20, keyword: str = "") -> List[Customer]:
        """获取客户列表"""
        return Customer.get_all(page, page_size, keyword)

    @staticmethod
    def search_customers(keyword: str) -> List[Customer]:
        """搜索客户"""
        return Customer.get_all(page=1, page_size=100, keyword=keyword)

    @staticmethod
    def get_customer_count(keyword: str = "") -> int:
        """获取客户数量"""
        return Customer.count(keyword)

    @staticmethod
    def get_customer_stats() -> dict:
        """获取客户统计"""
        db = Customer.__bases__[0].__dict__.get('_Database__db')
        from core.database import get_db
        db = get_db()

        # 按等级统计
        level_stats = {}
        for level, name in CUSTOMER_LEVELS.items():
            row = db.fetch_one("SELECT COUNT(*) FROM customers WHERE level=?", (level,))
            level_stats[name] = row[0] if row else 0

        # 按类型统计
        type_stats = {}
        for ctype, name in CUSTOMER_TYPES.items():
            row = db.fetch_one("SELECT COUNT(*) FROM customers WHERE type=?", (ctype,))
            type_stats[name] = row[0] if row else 0

        return {
            "total": Customer.count(),
            "by_level": level_stats,
            "by_type": type_stats
        }
