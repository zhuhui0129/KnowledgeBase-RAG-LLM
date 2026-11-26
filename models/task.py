# -*- coding: utf-8 -*-
"""
任务数据模型
"""
from typing import Optional, List
from datetime import datetime, date
from core.database import get_db


class Task:
    """任务模型"""

    def __init__(self, id: int = None, title: str = "", description: str = "",
                 task_type: str = "", priority: str = "medium", status: str = "pending",
                 related_type: str = "", related_id: int = 0, due_date: date = None,
                 assigned_to: str = "", completed_at: datetime = None,
                 created_at: datetime = None, updated_at: datetime = None):
        self.id = id
        self.title = title
        self.description = description
        self.task_type = task_type
        self.priority = priority
        self.status = status
        self.related_type = related_type
        self.related_id = related_id
        self.due_date = due_date
        self.assigned_to = assigned_to
        self.completed_at = completed_at
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()

    @staticmethod
    def from_row(row) -> 'Task':
        """从数据库行创建对象"""
        if row is None:
            return None
        return Task(
            id=row["id"],
            title=row["title"],
            description=row.get("description", ""),
            task_type=row.get("task_type", ""),
            priority=row.get("priority", "medium"),
            status=row.get("status", "pending"),
            related_type=row.get("related_type", ""),
            related_id=row.get("related_id", 0),
            due_date=row.get("due_date"),
            assigned_to=row.get("assigned_to", ""),
            completed_at=row.get("completed_at"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at")
        )

    def save(self) -> int:
        """保存任务"""
        db = get_db()

        if self.id:
            sql = """
                UPDATE tasks
                SET title=?, description=?, task_type=?, priority=?, status=?,
                    related_type=?, related_id=?, due_date=?, assigned_to=?,
                    completed_at=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """
            params = (self.title, self.description, self.task_type, self.priority, self.status,
                     self.related_type, self.related_id, self.due_date, self.assigned_to,
                     self.completed_at, self.id)
            db.execute(sql, params)
            return self.id
        else:
            sql = """
                INSERT INTO tasks (title, description, task_type, priority, status, related_type, related_id, due_date, assigned_to)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (self.title, self.description, self.task_type, self.priority, self.status,
                     self.related_type, self.related_id, self.due_date, self.assigned_to)
            self.id = db.execute(sql, params)
            return self.id

    def delete(self) -> bool:
        """删除任务"""
        if not self.id:
            return False
        db = get_db()
        db.execute("DELETE FROM tasks WHERE id=?", (self.id,))
        return True

    def complete(self) -> bool:
        """完成任务"""
        db = get_db()
        sql = "UPDATE tasks SET status='completed', completed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=?"
        db.execute(sql, (self.id,))
        return True

    @staticmethod
    def get_by_id(id: int) -> Optional['Task']:
        """根据 ID 获取任务"""
        db = get_db()
        row = db.fetch_one("SELECT * FROM tasks WHERE id=?", (id,))
        return Task.from_row(row)

    @staticmethod
    def get_all(page: int = 1, page_size: int = 20, status: str = "", assigned_to: str = "") -> List['Task']:
        """获取所有任务"""
        db = get_db()
        offset = (page - 1) * page_size

        conditions = []
        params = []

        if status:
            conditions.append("status=?")
            params.append(status)

        if assigned_to:
            conditions.append("assigned_to=?")
            params.append(assigned_to)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"SELECT * FROM tasks {where} ORDER BY priority DESC, due_date ASC LIMIT ? OFFSET ?"
        params.extend([page_size, offset])

        rows = db.fetch_all(sql, tuple(params))
        return [Task.from_row(row) for row in rows]

    @staticmethod
    def get_pending_count() -> int:
        """获取待处理任务数"""
        db = get_db()
        row = db.fetch_one("SELECT COUNT(*) FROM tasks WHERE status='pending'")
        return list(row.values())[0] if row else 0

    @staticmethod
    def get_overdue_count() -> int:
        """获取逾期任务数"""
        db = get_db()
        sql = "SELECT COUNT(*) FROM tasks WHERE status='pending' AND due_date < date('now')"
        row = db.fetch_one(sql)
        return list(row.values())[0] if row else 0

    def __repr__(self):
        return f"<Task {self.id}: {self.title}>"
