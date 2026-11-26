# -*- coding: utf-8 -*-
"""
HTML 解析器
从 VuePress 生成的 HTML 页面中提取正文内容，转换为 Markdown
"""

import re
from bs4 import BeautifulSoup, Tag
import html2text


def extract_page_content(html: str) -> dict:
    """
    从 HTML 页面中提取结构化内容

    Args:
        html: 页面 HTML 字符串

    Returns:
        {
            "title": str,           # 页面标题 (h1)
            "sections": [           # 章节列表
                {
                    "heading": str,     # 章节标题
                    "level": int,       # 标题级别 (1-6)
                    "content": str      # 章节内容 (Markdown)
                }
            ],
            "full_text": str,       # 完整正文 (Markdown)
            "toc": [str]            # 目录（所有标题）
        }
    """
    soup = BeautifulSoup(html, "lxml")

    # 提取正文区域
    content_div = soup.find("div", class_="theme-default-content")
    if not content_div:
        # 备用: 尝试其他选择器
        content_div = soup.find("main", class_="page")
    if not content_div:
        return {
            "title": "",
            "sections": [],
            "full_text": "",
            "toc": []
        }

    # 提取页面标题
    title = ""
    h1 = content_div.find("h1")
    if h1:
        title = h1.get_text(strip=True)
    else:
        # 正文区没有 h1 时，退回到 <title>「页面名 | YashanDB Doc」
        page_title = soup.find("title")
        if page_title:
            title = page_title.get_text(strip=True).split("|")[0].strip()

    # 清理内容
    _clean_content(content_div)

    # 提取目录
    toc = []
    for heading in content_div.find_all(re.compile(r"^h[1-6]$")):
        text = heading.get_text(strip=True)
        if text:
            toc.append(text)

    # 按章节拆分
    sections = _split_by_headings(content_div)

    # 转换为完整 Markdown
    h2t = html2text.HTML2Text()
    h2t.ignore_links = False
    h2t.ignore_images = True
    h2t.ignore_emphasis = False
    h2t.body_width = 0  # 不换行
    h2t.unicode_snob = True
    h2t.skip_internal_links = False

    full_text = h2t.handle(str(content_div))
    full_text = _clean_markdown(full_text)

    return {
        "title": title,
        "sections": sections,
        "full_text": full_text,
        "toc": toc
    }


def _clean_content(soup: Tag):
    """清理 HTML 内容，移除不需要的元素"""
    # 移除标题锚点链接 (# 链接)
    for anchor in soup.find_all("a", class_="header-anchor"):
        anchor.decompose()

    # 移除 SVG 图标
    for svg in soup.find_all("svg"):
        svg.decompose()

    # 移除脚本和样式
    for tag in soup.find_all(["script", "style", "iframe"]):
        tag.decompose()

    # 移除空的 blockquote (提示框装饰)
    for bq in soup.find_all("blockquote"):
        if not bq.get_text(strip=True):
            bq.decompose()


def _split_by_headings(content: Tag) -> list:
    """
    按标题拆分内容为章节列表

    第一个标题之前的「导语」段落单独作为 level=0 的章节保留：
    VuePress 把页面 <h1> 放在正文 div 外面，只有一段正文、没有子标题的页面
    （如 00YAC-Infrastructure）整篇都在导语里，丢掉就只剩标题了。

    Returns:
        [{"heading": str, "level": int, "content": str}, ...]
    """
    sections = []
    current_heading = None
    current_level = 0
    current_content = []
    preamble = []

    h2t = html2text.HTML2Text()
    h2t.ignore_links = False
    h2t.ignore_images = True
    h2t.body_width = 0
    h2t.unicode_snob = True

    for element in content.children:
        if not isinstance(element, Tag):
            continue

        # 检查是否是标题
        heading_match = re.match(r"^h([1-6])$", element.name)
        if heading_match:
            # 保存前一节
            if current_heading is not None:
                md_content = h2t.handle("".join(str(c) for c in current_content))
                md_content = _clean_markdown(md_content)
                if md_content.strip():
                    sections.append({
                        "heading": current_heading,
                        "level": current_level,
                        "content": md_content
                    })

            current_heading = element.get_text(strip=True)
            current_level = int(heading_match.group(1))
            current_content = []
        elif current_heading is not None:
            current_content.append(str(element))
        else:
            preamble.append(str(element))

    # 保存最后一节
    if current_heading is not None:
        md_content = h2t.handle("".join(str(c) for c in current_content))
        md_content = _clean_markdown(md_content)
        if md_content.strip():
            sections.append({
                "heading": current_heading,
                "level": current_level,
                "content": md_content
            })

    if preamble:
        md_content = _clean_markdown(h2t.handle("".join(preamble)))
        if md_content.strip():
            sections.insert(0, {"heading": "", "level": 0, "content": md_content})

    return sections


def _clean_markdown(text: str) -> str:
    """清理 Markdown 文本"""
    # 移除多余空行
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 移除行尾空白
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 移除 VuePress 特有的标记
    text = text.replace("{.header-anchor}", "")
    text = re.sub(r"\[#\]\([^)]+\)", "", text)  # 移除 [#](链接) 格式

    return text.strip()


def build_markdown_with_metadata(title: str, category: str, url: str, sections: list) -> str:
    """
    构建带元数据的 Markdown 文档

    在文档开头插入 YAML front matter，方便后续处理
    """
    front_matter = f"""---
title: "{title}"
category: "{category}"
source_url: "{url}"
---

"""
    body_parts = [f"# {title}\n"] if title else []

    for section in sections:
        # level=0/空标题是「导语」段落（页面 h1 在正文 div 外，正文没有子标题），只输出内容
        if section.get("heading"):
            body_parts.append(f"\n{'#' * section['level']} {section['heading']}\n")
        body_parts.append(section["content"])

    return front_matter + "\n".join(body_parts)
