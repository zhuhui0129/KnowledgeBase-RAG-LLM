# -*- coding: utf-8 -*-
"""
客户数据模型
"""
from typing import Optional, List
from datetime import datetime
from core.database import get_db


class Customer:
    """客户模型"""

    def __init__(self, id: int = None, name: str = "", email: str = "",
                 phone: str = "", company: str = "", type: str = "personal",
                 level: str = "normal", industry: str = "", address: str = "",
                 notes: str = "", created_at: datetime = None, updated_at: datetime = None):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.company = company
        self.type = type
        self.level = level
        self.industry = industry
        self.address = address
        self.notes = notes
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def from_row(row) -> 'Customer':
        """从数据库行创建对象"""
        if row is None:
            return None
        return Customer(
            id=row["id"],
            name=row["name"],
            email=row.get("email", ""),
            phone=row.get("phone", ""),
            company=row.get("company", ""),
            type=row.get("type", "personal"),
            level=row.get("level", "normal"),
            industry=row.get("industry", ""),
            address=row.get("address", ""),
            notes=row.get("notes", ""),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    def save(self) -> int:
        """保存客户"""
        db = get_db()

        if self.id:
            # 更新
            sql = """
                UPDATE customers
                SET name=?, email=?, phone=?, company=?, type=?, level=?,
                    industry=?, address=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (self.name, self.email, self.phone, self.company, self.type,
                     self.level, self.industry, self.address, self.notes, self.id)
            db.execute(sql, params)
            return self.id
        else:
            # 新增
            sql = """
                INSERT INTO customers (name, email, phone, company, type, level, industry, address, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (self.name, self.email, self.phone, self.company, self.type,
                     self.level, self.industry, self.address, self.notes)
            self.id = db.execute(sql, params)
            return self.id

    def delete(self) -> bool:
        """删除客户"""
        if not self.id:
            return False
        db = get_db()
        db.execute("DELETE FROM customers WHERE id=?", (self.id,))
        return True

    @staticmethod
    def get_by_id(id: int) -> Optional['Customer']:
        """根据 ID 获取客户"""
        db = get_db()
        row = db.fetch_one("SELECT * FROM customers WHERE id=?", (id,))
        return Customer.from_row(row)

    @staticmethod
    def get_all(page: int = 1, page_size: int = 20, keyword: str = "") -> List['Customer']:
        """获取所有客户"""
        db = get_db()
        offset = (page - 1) * page_size

        if keyword:
            sql = """
                SELECT * FROM customers
                WHERE name LIKE ? OR email LIKE ? OR phone LIKE ? OR company LIKE ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """
            params = (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", page_size, offset)
            rows = db.fetch_all(sql, params)
        else:
            sql = "SELECT * FROM customers ORDER BY created_at DESC LIMIT ? OFFSET ?"
            rows = db.fetch_all(sql, (page_size, offset))

        return [Customer.from_row(row) for row in rows]

    @staticmethod
    def count(keyword: str = "") -> int:
        """统计客户数量"""
        db = get_db()
        if keyword:
            sql = "SELECT COUNT(*) FROM customers WHERE name LIKE ? OR email LIKE ? OR phone LIKE ? OR company LIKE ?"
            row = db.fetch_one(sql, (f"%{keyword}%", f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"))
        else:
            row = db.fetch_one("SELECT COUNT(*) FROM customers")
        return list(row.values())[0] if row else 0

    def __repr__(self):
        return f"<Customer {self.id}: {self.name}>"
