# -*- coding: utf-8 -*-
"""
商机数据模型
"""
from typing import Optional, List
from datetime import datetime, date
from core.database import get_db


class Opportunity:
    """商机模型"""

    def __init__(self, id: int = None, name: str = "", customer_id: int = 0,
                 stage: str = "discovery", amount: float = 0, probability: int = 0,
                 expected_close_date: date = None, notes: str = "",
                 created_at: datetime = None, updated_at: datetime = None):
        self.id = id
        self.name = name
        self.customer_id = customer_id
        self.stage = stage
        self.amount = amount
        self.probability = probability
        self.expected_close_date = expected_close_date
        self.notes = notes
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def from_row(row) -> 'Opportunity':
        """从数据库行创建对象"""
        if row is None:
            return None
        return Opportunity(
            id=row["id"],
            name=row["name"],
            customer_id=row["customer_id"],
            stage=row.get("stage", "discovery"),
            amount=row.get("amount", 0),
            probability=row.get("probability", 0),
            expected_close_date=row.get("expected_close_date"),
            notes=row.get("notes", ""),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    def save(self) -> int:
        """保存商机"""
        db = get_db()

        if self.id:
            sql = """
                UPDATE opportunities
                SET name=?, customer_id=?, stage=?, amount=?, probability=?,
                    expected_close_date=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (self.name, self.customer_id, self.stage, self.amount,
                     self.probability, self.expected_close_date, self.notes, self.id)
            db.execute(sql, params)
            return self.id
        else:
            sql = """
                INSERT INTO opportunities (name, customer_id, stage, amount, probability, expected_close_date, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            params = (self.name, self.customer_id, self.stage, self.amount,
                     self.probability, self.expected_close_date, self.notes)
            self.id = db.execute(sql, params)
            return self.id

    def delete(self) -> bool:
        """删除商机"""
        if not self.id:
            return False
        db = get_db()
        db.execute("DELETE FROM opportunities WHERE id=?", (self.id,))
        return True

    @staticmethod
    def get_by_id(id: int) -> Optional['Opportunity']:
        """根据 ID 获取商机"""
        db = get_db()
        row = db.fetch_one("SELECT * FROM opportunities WHERE id=?", (id,))
        return Opportunity.from_row(row)

    @staticmethod
    def get_all(page: int = 1, page_size: int = 20, stage: str = "") -> List['Opportunity']:
        """获取所有商机"""
        db = get_db()
        offset = (page - 1) * page_size

        if stage:
            sql = "SELECT * FROM opportunities WHERE stage=? ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params = (stage, page_size, offset)
        else:
            sql = "SELECT * FROM opportunities ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params = (page_size, offset)

        rows = db.fetch_all(sql, params)
        return [Opportunity.from_row(row) for row in rows]

    @staticmethod
    def count(stage: str = "") -> int:
        """统计商机数量"""
        db = get_db()
        if stage:
            row = db.fetch_one("SELECT COUNT(*) FROM opportunities WHERE stage=?", (stage,))
        else:
            row = db.fetch_one("SELECT COUNT(*) FROM opportunities")
        return list(row.values())[0] if row else 0

    @staticmethod
    def get_total_amount() -> float:
        """获取商机总金额"""
        db = get_db()
        row = db.fetch_one("SELECT SUM(amount) as total FROM opportunities WHERE stage != 'closed_lost'")
        return row["total"] if row and row["total"] else 0

    @staticmethod
    def get_by_stage() -> dict:
        """按阶段统计"""
        db = get_db()
        sql = """
            SELECT stage, COUNT(*) as count, SUM(amount) as total
            FROM opportunities
            GROUP BY stage
        """
        rows = db.fetch_all(sql)
        return {row["stage"]: {"count": row["count"], "total": row["total"]} for row in rows}

    def __repr__(self):
        return f"<Opportunity {self.id}: {self.name}>"
