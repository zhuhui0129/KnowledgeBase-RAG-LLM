# -*- coding: utf-8 -*-
"""
检索效果评测

18 条问题（12 条自然语言 + 6 条精确标识符），对 vector / bm25 / hybrid 三种模式
计算 Hit@1、Hit@3、MRR，用来指导融合权重调整。

用法:
    .venv/bin/python scripts/eval_retrieval.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.retrieval import local_index as li

# (问题, 期望命中的文档文件名列表)
# 2026-11-26 语料从 MVP 取样扩到 2959 篇后，有些问题出现了更贴题的文档，
# 这里把新出现的「同等或更好」的答案补进期望列表（只增不删，原期望仍然算命中）。
EVAL_SET = [
    # ---------- 自然语言提问：靠语义向量 ----------
    ("YashanDB 是什么？", ["Product-Overview/About-YashanDB.md"]),
    ("如何创建分区表？", ["Product-Concepts/Partitions.md"]),
    (
        "归档日志满了怎么处理？",
        [
            "Database-Administration/Archive-Log-File-Management.md",
            "Database-Administration/Archive-Management.md",
        ],
    ),
    (
        "事务隔离级别有哪些？",
        [
            "Product-Concepts/Data-Concurrency-Control-and-Consistency.md",
            "SQL-Statements/SET-TRANSACTION.md",  # 直接列出隔离级别
            "Development-Guide/Manage-Transactions.md",
        ],
    ),
    ("如何查看表空间的使用率？", ["Database-Administration/00Tablespace-Management.md"]),
    (
        "共享集群需要几台服务器？",
        [
            "Product-Overview/Physical-Specifications.md",
            "Product-Concepts/00YashanDB-System-Architecture.md",
            "Installation-and-Upgrade/Preparing-the-Servers.md",  # 给出「四台服务器+两台共享存储」示例
            "Product-Security/YashanDB-for-Cluster.md",
        ],
    ),
    ("如何创建索引？", ["Product-Concepts/Indexes.md"]),
    # 注意：00Backup-and-Recovery.md 是只有标题的容器页（正文 7 个字），检索会被过滤，期望值指向正文页
    ("备份恢复有哪几种方式？", ["Database-Administration/Backup-and-Recovery.md"]),
    (
        "如何修改用户密码？",
        [
            "SQL-Statements/ALTER-USER.md",
            "Product-Concepts/User-Management.md",
            "Product-Security/Managing-Users.md",  # 「修改用户属性信息」章节
        ],
    ),
    ("安全审计怎么配置？", ["Product-Security/Audit-Basic-Configuration.md", "Product-Concepts/Audit.md"]),
    ("SQL 执行计划怎么看？", ["Performance-Tuning/Execution-Plan.md"]),
    (
        "分布式集群的 CN 节点是做什么的？",
        [
            "Product-Concepts/Appx-Glossary.md",
            "Installation-and-Upgrade/CN-Node-Scaling.md",
            "Product-Concepts/Basic-of-Cluster.md",  # 直接定义 CN
            "Reference-Manual/Database-Process-and-Thread.md",
        ],
    ),
    # ---------- 精确标识符：靠 BM25 ----------
    ("AUTOTRACE 怎么用？", ["Performance-Tuning/AUTOTRACE.md"]),
    ("Hint 的使用方法", ["Performance-Tuning/Hint.md"]),
    ("BACKUP ARCHIVELOG 语法", ["SQL-Statements/BACKUP-ARCHIVELOG.md"]),
    ("OUTLINE 是什么", ["Performance-Tuning/Outline.md"]),
    ("ANALYZE TABLE 的作用", ["SQL-Statements/ANALYZE-TABLE.md"]),
    ("YAC 是什么", ["Product-Concepts/00YAC-Infrastructure.md", "Product-Concepts/Yashan-Cluster-Service.md"]),
]

TOP_K = 5


def _expected_html(expected):
    return {e.split("/")[-1].replace(".md", ".html") for e in expected}


def evaluate(mode: str, rows, rerank: bool = False) -> dict:
    hits_at_1 = hits_at_3 = 0
    rr = 0.0
    ranks = []

    for query, expected in rows:
        exp = _expected_html(expected)
        hits = li.search(query, top_k=TOP_K, mode=mode, rerank=rerank)
        rank = next(
            (r for r, h in enumerate(hits, 1) if h["source_url"].split("/")[-1] in exp),
            None,
        )
        ranks.append(rank)
        if rank:
            rr += 1 / rank
            hits_at_1 += rank == 1
            hits_at_3 += rank <= 3

    n = len(rows)
    return {
        "mode": mode,
        "hit@1": f"{hits_at_1}/{n}",
        "hit@3": f"{hits_at_3}/{n}",
        "mrr": round(rr / n, 3),
        "ranks": ranks,
    }


def main():
    li.get_index()
    li.get_bm25()

    subsets = {
        "ALL": EVAL_SET,
        "NL(自然语言)": EVAL_SET[:12],
        "KW(标识符)": EVAL_SET[12:],
    }

    for name, rows in subsets.items():
        print(f"\n=== {name} ({len(rows)} 条) ===")
        for label, mode, rerank in (
            ("vector", "vector", False),
            ("bm25", "bm25", False),
            ("hybrid", "hybrid", False),
            ("hybrid+rerank", "hybrid", True),
        ):
            r = evaluate(mode, rows, rerank=rerank)
            print(f"  {label:14s} Hit@1={r['hit@1']:>7s} Hit@3={r['hit@3']:>7s} MRR={r['mrr']:.3f}  ranks={r['ranks']}")


if __name__ == "__main__":
    main()