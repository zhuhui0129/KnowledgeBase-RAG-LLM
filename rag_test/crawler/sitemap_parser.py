# -*- coding: utf-8 -*-
"""
Sitemap 解析器
从 sitemap.xml 中提取所有文档 URL，按分类组织
"""

import requests
import xml.etree.ElementTree as ET
from typing import Dict, List
from collections import defaultdict
import re


# MVP 优先采集的分类及选取策略
# True = 全选, int = 选取页面数上限
MVP_CATEGORIES = {
    "Product-Overview": True,           # 22 页全选
    "Product-Concepts": True,           # 51 页全选
    "Getting-Started": True,            # 7 页全选
    "Performance-Tuning": True,         # 29 页全选
    "Installation-and-Upgrade": 20,     # 63 页选 20
    "Database-Administration": 30,      # 85 页选 30
    "SQL-Statements": 30,               # 108 页选 30
    "Built-in-Functions": 20,           # 318 页选 20
    "Development-Guide": 20,            # 992 页选 20
    "Product-Security": 15,             # 47 页选 15
}


def parse_sitemap(sitemap_url: str) -> List[str]:
    """
    解析 sitemap.xml，返回所有页面 URL 列表

    Args:
        sitemap_url: sitemap.xml 的 URL

    Returns:
        所有页面 URL 的列表
    """
    print(f"[Sitemap] 正在获取: {sitemap_url}")
    response = requests.get(sitemap_url, timeout=30)
    response.raise_for_status()

    # 解析 XML
    root = ET.fromstring(response.content)
    namespace = {"ns": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    urls = []
    for url_elem in root.findall(".//ns:url", namespace):
        loc = url_elem.find("ns:loc", namespace)
        if loc is not None and loc.text:
            urls.append(loc.text)

    print(f"[Sitemap] 共发现 {len(urls)} 个页面")
    return urls


def categorize_urls(urls: List[str], base_path: str = "/yashandb/23.4alpha/zh/") -> Dict[str, List[str]]:
    """
    将 URL 按文档分类组织

    Args:
        urls: URL 列表
        base_path: 文档路径前缀

    Returns:
        {分类名: [URL列表]} 的字典
    """
    categories = defaultdict(list)

    for url in urls:
        # 提取路径部分
        if base_path in url:
            path = url.split(base_path, 1)[1]
        else:
            continue

        # 跳过索引页
        if path == "" or path == "index.html":
            continue

        # 提取分类（取第一或第二级目录）
        parts = path.split("/")
        if len(parts) >= 2:
            # All-Manuals/Category/Page.html 或 SQL-Guide/Category/Page.html
            if parts[0] in ("All-Manuals", "SQL-Guide", "Install-Guide", "Get-Started"):
                if len(parts) >= 3:
                    category = parts[1]
                else:
                    category = parts[0]
            else:
                category = parts[0]
        elif len(parts) == 1:
            category = "root"
        else:
            category = "other"

        categories[category].append(url)

    return dict(categories)


def select_mvp_urls(categories: Dict[str, List[str]], mvp_config: Dict = None) -> Dict[str, List[str]]:
    """
    根据 MVP 配置选取核心文档 URL

    Args:
        categories: 分类后的 URL 字典
        mvp_config: MVP 配置，默认使用 MVP_CATEGORIES

    Returns:
        选取后的 {分类名: [URL列表]} 字典
    """
    if mvp_config is None:
        mvp_config = MVP_CATEGORIES

    selected = {}
    total = 0

    for category, urls in categories.items():
        if category not in mvp_config:
            continue

        config = mvp_config[category]

        if config is True:
            # 全选
            selected[category] = urls
        elif isinstance(config, int):
            # 选取指定数量（优先选概述页/索引页）
            # 排序策略: 含 "00" 前缀的概述页优先，然后按文件名排序
            def sort_key(url):
                filename = url.split("/")[-1]
                if filename.startswith("00"):
                    return (0, filename)  # 概述页排最前
                return (1, filename)

            sorted_urls = sorted(urls, key=sort_key)
            selected[category] = sorted_urls[:config]

        count = len(selected[category])
        total += count
        print(f"[MVP] {category}: 选取 {count}/{len(urls)} 页")

    print(f"[MVP] 总计选取 {total} 页")
    return selected


def url_to_category_and_title(url: str, base_path: str = "/yashandb/23.4alpha/zh/") -> tuple:
    """
    从 URL 提取分类和标题

    Returns:
        (category, title) 元组
    """
    if base_path in url:
        path = url.split(base_path, 1)[1]
    else:
        return ("unknown", "unknown")

    parts = path.replace(".html", "").split("/")

    # 文件名就是标题
    title = parts[-1] if parts else "unknown"

    # 分类取中间部分
    if len(parts) >= 3:
        category = parts[1] if parts[0] in ("All-Manuals", "SQL-Guide", "Install-Guide", "Get-Started") else parts[0]
    elif len(parts) == 2:
        category = parts[0]
    else:
        category = "root"

    return (category, title)


if __name__ == "__main__":
    # 测试
    SITEMAP_URL = "https://cod-doc.yasdb.com/yashandb/23.4alpha/sitemap.xml"
    urls = parse_sitemap(SITEMAP_URL)
    categories = categorize_urls(urls)

    print("\n--- 所有分类 ---")
    for cat, urls_list in sorted(categories.items(), key=lambda x: -len(x[1])):
        print(f"  {cat}: {len(urls_list)} 页")

    print("\n--- MVP 选取 ---")
    mvp_urls = select_mvp_urls(categories)
