# -*- coding: utf-8 -*-
"""
营销活动数据模型
"""
from typing import Optional, List
from datetime import datetime, date
from core.database import get_db


class Campaign:
    """营销活动模型"""

    def __init__(self, id: int = None, name: str = "", type: str = "",
                 status: str = "draft", start_date: date = None, end_date: date = None,
                 budget: float = 0, target_count: int = 0, actual_count: int = 0,
                 leads_generated: int = 0, conversion_rate: float = 0, notes: str = "",
                 created_at: datetime = None, updated_at: datetime = None):
        self.id = id
        self.name = name
        self.type = type
        self.status = status
        self.start_date = start_date
        self.end_date = end_date
        self.budget = budget
        self.target_count = target_count
        self.actual_count = actual_count
        self.leads_generated = leads_generated
        self.conversion_rate = conversion_rate
        self.notes = notes
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def from_row(row) -> 'Campaign':
        """从数据库行创建对象"""
        if row is None:
            return None
        return Campaign(
            id=row["id"],
            name=row["name"],
            type=row.get("type", ""),
            status=row.get("status", "draft"),
            start_date=row.get("start_date"),
            end_date=row.get("end_date"),
            budget=row.get("budget", 0),
            target_count=row.get("target_count", 0),
            actual_count=row.get("actual_count", 0),
            leads_generated=row.get("leads_generated", 0),
            conversion_rate=row.get("conversion_rate", 0),
            notes=row.get("notes", ""),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    def save(self) -> int:
        """保存活动"""
        db = get_db()

        if self.id:
            sql = """
                UPDATE campaigns
                SET name=?, type=?, status=?, start_date=?, end_date=?, budget=?,
                    target_count=?, actual_count=?, leads_generated=?, conversion_rate=?,
                    notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (self.name, self.type, self.status, self.start_date, self.end_date,
                     self.budget, self.target_count, self.actual_count, self.leads_generated,
                     self.conversion_rate, self.notes, self.id)
            db.execute(sql, params)
            return self.id
        else:
            sql = """
                INSERT INTO campaigns (name, type, status, start_date, end_date, budget, target_count, actual_count, leads_generated, conversion_rate, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (self.name, self.type, self.status, self.start_date, self.end_date,
                     self.budget, self.target_count, self.actual_count, self.leads_generated,
                     self.conversion_rate, self.notes)
            self.id = db.execute(sql, params)
            return self.id

    def delete(self) -> bool:
        """删除活动"""
        if not self.id:
            return False
        db = get_db()
        db.execute("DELETE FROM campaigns WHERE id=?", (self.id,))
        return True

    @staticmethod
    def get_by_id(id: int) -> Optional['Campaign']:
        """根据 ID 获取活动"""
        db = get_db()
        row = db.fetch_one("SELECT * FROM campaigns WHERE id=?", (id,))
        return Campaign.from_row(row)

    @staticmethod
    def get_all(page: int = 1, page_size: int = 20, status: str = "") -> List['Campaign']:
        """获取所有活动"""
        db = get_db()
        offset = (page - 1) * page_size

        if status:
            sql = "SELECT * FROM campaigns WHERE status=? ORDER BY start_date DESC LIMIT ? OFFSET ?"
            params = (status, page_size, offset)
        else:
            sql = "SELECT * FROM campaigns ORDER BY start_date DESC LIMIT ? OFFSET ?"
            params = (page_size, offset)

        rows = db.fetch_all(sql, params)
        return [Campaign.from_row(row) for row in rows]

    @staticmethod
    def count(status: str = "") -> int:
        """统计活动数量"""
        db = get_db()
        if status:
            row = db.fetch_one("SELECT COUNT(*) FROM campaigns WHERE status=?", (status,))
        else:
            row = db.fetch_one("SELECT COUNT(*) FROM campaigns")
        return list(row.values())[0] if row else 0

    @staticmethod
    def get_active() -> List['Campaign']:
        """获取进行中的活动"""
        db = get_db()
        sql = "SELECT * FROM campaigns WHERE status='active' AND date('now') BETWEEN start_date AND end_date"
        rows = db.fetch_all(sql)
        return [Campaign.from_row(row) for row in rows]

    @staticmethod
    def get_total_budget() -> float:
        """获取总预算"""
        db = get_db()
        row = db.fetch_one("SELECT SUM(budget) as total FROM campaigns")
        return row["total"] if row and row["total"] else 0

    def __repr__(self):
        return f"<Campaign {self.id}: {self.name}>"
