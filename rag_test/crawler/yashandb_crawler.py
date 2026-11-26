# -*- coding: utf-8 -*-
"""
YashanDB 文档爬虫主程序
从 sitemap 获取 URL → 逐页爬取 → 提取内容 → 保存为 Markdown 文件
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from tqdm import tqdm

# 添加项目根目录到 path
sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.sitemap_parser import parse_sitemap, categorize_urls, select_mvp_urls, url_to_category_and_title
from crawler.html_parser import extract_page_content, build_markdown_with_metadata


# 配置
SITEMAP_URL = "https://cod-doc.yasdb.com/yashandb/23.4alpha/sitemap.xml"
DOC_BASE_URL = "https://cod-doc.yasdb.com/yashandb/23.4alpha/zh/"
# sitemap 里给的是 doc.yashandb.com，该域名现在只返回 SPA 空壳（<title>404</title>），
# 实际静态页面在 cod-doc.yasdb.com，抓取前统一改写域名
HOST_REWRITE = {
    "https://doc.yashandb.com/": "https://cod-doc.yasdb.com/",
    "http://doc.yashandb.com/": "https://cod-doc.yasdb.com/",
}


def _normalize_url(url: str) -> str:
    for old, new in HOST_REWRITE.items():
        if url.startswith(old):
            return new + url[len(old):]
    return url


OUTPUT_DIR = Path(__file__).parent.parent / "raw_docs"
METADATA_FILE = OUTPUT_DIR / "_metadata.json"
CRAWL_DELAY = 0.5  # 请求间隔（秒），避免给服务器太大压力
MAX_RETRIES = 3


def fetch_page(url: str, retries: int = MAX_RETRIES) -> str:
    """
    获取页面 HTML 内容，带重试机制
    """
    for attempt in range(retries):
        try:
            response = requests.get(
                _normalize_url(url),
                timeout=30,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
                }
            )
            response.raise_for_status()
            # 站点 HTML 没有声明 charset，requests 会按 ISO-8859-1 解码导致中文乱码
            response.encoding = "utf-8"
            return response.text
        except requests.RequestException as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)  # 指数退避
                continue
            raise RuntimeError(f"Failed to fetch {url} after {retries} retries: {e}")


def crawl_category(category: str, urls: list, output_dir: Path) -> list:
    """
    爬取一个分类下的所有页面

    Returns:
        元数据列表
    """
    category_dir = output_dir / category
    category_dir.mkdir(parents=True, exist_ok=True)

    metadata_list = []
    empty_count = 0

    for url in tqdm(urls, desc=f"  爬取 {category}", leave=False):
        # 从 URL 提取文件名
        filename = url.split("/")[-1].replace(".html", "")
        # 规范化文件名
        filename = filename.replace("&amp;", "and").replace("&", "and")

        try:
            # 获取页面
            html = fetch_page(url)

            # 提取内容
            page_data = extract_page_content(html)

            if not page_data["full_text"].strip():
                empty_count += 1
                print(f"  ⚠️  正文为空，跳过 {url}")
                continue

            # 构建带元数据的 Markdown
            title = page_data["title"] or filename
            markdown = build_markdown_with_metadata(title, category, url, page_data["sections"])

            # 保存文件
            md_file = category_dir / f"{filename}.md"
            md_file.write_text(markdown, encoding="utf-8")

            # 记录元数据
            metadata_list.append({
                "url": url,
                "filename": str(md_file.relative_to(output_dir)),
                "category": category,
                "title": title,
                "sections_count": len(page_data["sections"]),
                "text_length": len(page_data["full_text"]),
                "crawl_time": datetime.now().isoformat()
            })

            # 请求间隔
            time.sleep(CRAWL_DELAY)

        except Exception as e:
            print(f"  ❌ 跳过 {url}: {e}")
            continue

    return metadata_list


def run_crawl(mvp_only: bool = True, only_categories: Optional[List[str]] = None):
    """
    执行爬取任务

    Args:
        mvp_only: 是否只爬取 MVP 核心文档
        only_categories: 只爬这几个分类，且该分类内全量爬取（忽略 MVP 取样）
    """
    print("=" * 60)
    print("🕷️  YashanDB 文档爬虫")
    print("=" * 60)

    # 1. 解析 sitemap
    all_urls = parse_sitemap(SITEMAP_URL)

    # 2. 分类
    categories = categorize_urls(all_urls)
    print(f"\n📁 文档分类 ({len(categories)} 个):")
    for cat, urls_list in sorted(categories.items(), key=lambda x: -len(x[1])):
        print(f"   {cat}: {len(urls_list)} 页")

    # 3. 选取目标页面
    if only_categories:
        unknown = [c for c in only_categories if c not in categories]
        if unknown:
            raise SystemExit(f"未知分类: {unknown}\n可选: {sorted(categories)}")
        target_urls = {c: categories[c] for c in only_categories}
    elif mvp_only:
        target_urls = select_mvp_urls(categories)
    else:
        target_urls = categories

    # 4. 创建输出目录
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 5. 逐分类爬取
    all_metadata = []
    total_pages = sum(len(urls) for urls in target_urls.values())
    print(f"\n🚀 开始爬取 (共 {total_pages} 页)...")

    for category, urls in target_urls.items():
        metadata = crawl_category(category, urls, OUTPUT_DIR)
        all_metadata.extend(metadata)
        print(f"  ✅ {category}: {len(metadata)} 页成功")

    # 6. 保存元数据（按 URL 合并：分类增量爬取不能把之前爬过的其它分类冲掉）
    metadata_file = OUTPUT_DIR / "_metadata.json"
    merged = {}
    if metadata_file.exists():
        try:
            for page in json.loads(metadata_file.read_text(encoding="utf-8")).get("pages", []):
                merged[page["url"]] = page
        except Exception as e:
            print(f"  ⚠️  读取旧元数据失败，将重建: {e}")
    for page in all_metadata:
        merged[page["url"]] = page
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump({
            "crawl_time": datetime.now().isoformat(),
            "total_pages": len(merged),
            "mvp_only": mvp_only,
            "pages": sorted(merged.values(), key=lambda p: p["url"])
        }, f, ensure_ascii=False, indent=2)

    # 7. 输出统计
    print(f"\n{'=' * 60}")
    print(f"✅ 爬取完成!")
    print(f"   本次页面: {len(all_metadata)}")
    print(f"   元数据总页面: {len(merged)}")

    # 分类统计
    from collections import Counter
    cat_counts = Counter(m["category"] for m in all_metadata)
    print(f"\n   分类统计:")
    for cat, count in cat_counts.most_common():
        print(f"     {cat}: {count} 页")

    return all_metadata


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="YashanDB 文档爬虫")
    parser.add_argument("--full", action="store_true", help="爬取全部文档（非 MVP）")
    parser.add_argument(
        "--categories",
        nargs="+",
        help="只爬指定分类并全量爬取（如 --categories SQL-Statements），可多个",
    )
    args = parser.parse_args()

    run_crawl(mvp_only=not args.full, only_categories=args.categories)
