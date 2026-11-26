# -*- coding: utf-8 -*-
"""
线索数据模型
"""
from typing import Optional, List
from datetime import datetime
from core.database import get_db


class Lead:
    """线索模型"""

    def __init__(self, id: int = None, name: str = "", email: str = "",
                 phone: str = "", company: str = "", source: str = "",
                 status: str = "new", assigned_to: str = "", score: int = 0,
                 notes: str = "", converted_customer_id: int = None,
                 converted_at: datetime = None, created_at: datetime = None,
                 updated_at: datetime = None):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.company = company
        self.source = source
        self.status = status
        self.assigned_to = assigned_to
        self.score = score
        self.notes = notes
        self.converted_customer_id = converted_customer_id
        self.converted_at = converted_at
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def from_row(row) -> 'Lead':
        """从数据库行创建对象"""
        if row is None:
            return None
        return Lead(
            id=row["id"],
            name=row["name"],
            email=row["email"] if "email" in row.keys() else "",
            phone=row["phone"] if "phone" in row.keys() else "",
            company=row["company"] if "company" in row.keys() else "",
            source=row["source"] if "source" in row.keys() else "",
            status=row["status"] if "status" in row.keys() else "new",
            assigned_to=row["assigned_to"] if "assigned_to" in row.keys() else "",
            score=row["score"] if "score" in row.keys() else 0,
            notes=row["notes"] if "notes" in row.keys() else "",
            converted_customer_id=row["converted_customer_id"] if "converted_customer_id" in row.keys() else None,
            converted_at=row["converted_at"] if "converted_at" in row.keys() else None,
            created_at=row["created_at"] if "created_at" in row.keys() else None,
            updated_at=row["updated_at"] if "updated_at" in row.keys() else None
        )

    def save(self) -> int:
        """保存线索"""
        db = get_db()

        if self.id:
            sql = """
                UPDATE leads
                SET name=?, email=?, phone=?, company=?, source=?, status=?,
                    assigned_to=?, score=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (self.name, self.email, self.phone, self.company, self.source,
                     self.status, self.assigned_to, self.score, self.notes, self.id)
            db.execute(sql, params)
            return self.id
        else:
            sql = """
                INSERT INTO leads (name, email, phone, company, source, status, assigned_to, score, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (self.name, self.email, self.phone, self.company, self.source,
                     self.status, self.assigned_to, self.score, self.notes)
            self.id = db.execute(sql, params)
            return self.id

    def delete(self) -> bool:
        """删除线索"""
        if not self.id:
            return False
        db = get_db()
        db.execute("DELETE FROM leads WHERE id=?", (self.id,))
        return True

    @staticmethod
    def get_by_id(id: int) -> Optional['Lead']:
        """根据 ID 获取线索"""
        db = get_db()
        row = db.fetch_one("SELECT * FROM leads WHERE id=?", (id,))
        return Lead.from_row(row)

    @staticmethod
    def get_all(page: int = 1, page_size: int = 20, status: str = "", keyword: str = "") -> List['Lead']:
        """获取所有线索"""
        db = get_db()
        offset = (page - 1) * page_size

        conditions = []
        params = []

        if status:
            conditions.append("status=?")
            params.append(status)

        if keyword:
            conditions.append("(name LIKE ? OR email LIKE ? OR phone LIKE ? OR company LIKE ?)")
            params.extend([f"%{keyword}%"] * 4)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"SELECT * FROM leads {where} ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])

        rows = db.fetch_all(sql, tuple(params))
        return [Lead.from_row(row) for row in rows]

    @staticmethod
    def count(status: str = "", keyword: str = "") -> int:
        """统计线索数量"""
        db = get_db()

        conditions = []
        params = []

        if status:
            conditions.append("status=?")
            params.append(status)

        if keyword:
            conditions.append("(name LIKE ? OR email LIKE ? OR phone LIKE ? OR company LIKE ?)")
            params.extend([f"%{keyword}%"] * 4)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"SELECT COUNT(*) FROM leads {where}"

        if params:
            row = db.fetch_one(sql, tuple(params))
        else:
            row = db.fetch_one(sql)

        return list(row.values())[0] if row else 0

    @staticmethod
    def get_by_status() -> dict:
        """按状态统计线索"""
        db = get_db()
        sql = """
            SELECT status, COUNT(*) as count
            FROM leads
            GROUP BY status
        """
        rows = db.fetch_all(sql)
        return {row["status"]: row["count"] for row in rows}

    def convert_to_customer(self, customer_id: int) -> bool:
        """转化为客户"""
        db = get_db()
        sql = """
            UPDATE leads
            SET status='converted', converted_customer_id=?, converted_at=CURRENT_TIMESTAMP
            WHERE id=?
        """
        db.execute(sql, (customer_id, self.id))
        return True

    def __repr__(self):
        return f"<Lead {self.id}: {self.name}>"
