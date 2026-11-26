# -*- coding: utf-8 -*-
"""
数据库连接与管理
"""
import sqlite3
import os
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

from core.config import DATABASE_URL, BASE_DIR


class Database:
    """数据库管理类"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            # 从 DATABASE_URL 解析路径
            db_file = BASE_DIR / "data" / "crm.db"
        else:
            db_file = Path(db_path)

        # 确保目录存在
        db_file.parent.mkdir(parents=True, exist_ok=True)

        self.db_path = str(db_file)
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)

        # 使用 dict_factory 让查询返回字典
        conn.row_factory = lambda c, r: dict(zip([col[0] for col in c.description], r))

        # 启用外键约束
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def get_cursor(self):
        """获取数据库游标的上下文管理器"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def _init_database(self):
        """初始化数据库表"""
        with self.get_cursor() as cursor:
            # 客户表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    company TEXT,
                    type TEXT DEFAULT 'personal',
                    level TEXT DEFAULT 'normal',
                    industry TEXT,
                    address TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 线索表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    company TEXT,
                    source TEXT,
                    status TEXT DEFAULT 'new',
                    assigned_to TEXT,
                    score INTEGER DEFAULT 0,
                    notes TEXT,
                    converted_customer_id INTEGER,
                    converted_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (converted_customer_id) REFERENCES customers(id)
                )
            """)

            # 商机表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS opportunities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    customer_id INTEGER NOT NULL,
                    stage TEXT DEFAULT 'discovery',
                    amount REAL DEFAULT 0,
                    probability INTEGER DEFAULT 0,
                    expected_close_date DATE,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (customer_id) REFERENCES customers(id)
                )
            """)

            # 任务表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    task_type TEXT,
                    priority TEXT DEFAULT 'medium',
                    status TEXT DEFAULT 'pending',
                    related_type TEXT,
                    related_id INTEGER,
                    due_date DATE,
                    assigned_to TEXT,
                    completed_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 营销活动表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    type TEXT,
                    status TEXT DEFAULT 'draft',
                    start_date DATE,
                    end_date DATE,
                    budget REAL,
                    target_count INTEGER,
                    actual_count INTEGER,
                    leads_generated INTEGER DEFAULT 0,
                    conversion_rate REAL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 互动记录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    related_type TEXT NOT NULL,
                    related_id INTEGER NOT NULL,
                    type TEXT,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

        print(f"✅ 数据库初始化完成: {self.db_path}")

    def execute(self, sql: str, params: tuple = None):
        """执行 SQL"""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.lastrowid

    def fetch_one(self, sql: str, params: tuple = None):
        """查询单条"""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.fetchone()

    def fetch_all(self, sql: str, params: tuple = None):
        """查询多条"""
        with self.get_cursor() as cursor:
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)
            return cursor.fetchall()

    def close(self):
        """关闭连接"""
        pass  # 使用上下文管理器，不需要手动关闭


# 全局数据库实例
db = Database()


def get_db() -> Database:
    """获取数据库实例"""
    return db
