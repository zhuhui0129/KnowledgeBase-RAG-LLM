# -*- coding: utf-8 -*-
"""
Markdown 感知文本切分器
按标题层级切分文档，保持语义完整性
"""

import re
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class TextChunk:
    """文本块"""
    content: str
    metadata: Dict


class MarkdownSplitter:
    """
    Markdown 感知切分器

    切分策略:
    1. 优先按 ## 二级标题切分（保持章节完整）
    2. 如果单章节 > max_tokens → 按 ### 三级标题再切
    3. 如果仍 > max_tokens → 按段落切分，保留 overlap
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: Optional[List[str]] = None
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n## ", "\n### ", "\n\n", "\n"]

    def split_documents(self, documents: list) -> List[TextChunk]:
        """
        切分文档列表

        Args:
            documents: Document 对象列表 (有 page_content 和 metadata 属性)

        Returns:
            TextChunk 列表
        """
        chunks = []

        for doc in documents:
            doc_chunks = self._split_single_document(doc.page_content, doc.metadata)
            chunks.extend(doc_chunks)

        print(f"✂️  切分完成: {len(documents)} 个文档 → {len(chunks)} 个 chunks")
        return chunks

    def _split_single_document(self, content: str, base_metadata: Dict) -> List[TextChunk]:
        """切分单个文档"""
        # 移除 front matter
        content = self._remove_front_matter(content)

        # 先按二级标题切分
        sections = self._split_by_heading(content, level=2)

        chunks = []
        chunk_index = 0

        for section in sections:
            heading = section.get("heading", "")
            section_content = section.get("content", "")

            # 估算 token 数（中文约 1.5 字符/token）
            estimated_tokens = len(section_content) / 1.5

            if estimated_tokens <= self.chunk_size:
                # 整个章节作为一个 chunk
                metadata = {
                    **base_metadata,
                    "section": heading,
                    "chunk_index": chunk_index,
                }
                chunks.append(TextChunk(content=section_content, metadata=metadata))
                chunk_index += 1
            else:
                # 章节太大，按三级标题再切
                sub_sections = self._split_by_heading(section_content, level=3)

                for sub_section in sub_sections:
                    sub_content = sub_section.get("content", "")
                    sub_heading = sub_section.get("heading", "")

                    if len(sub_content) / 1.5 <= self.chunk_size:
                        metadata = {
                            **base_metadata,
                            "section": heading,
                            "subsection": sub_heading,
                            "chunk_index": chunk_index,
                        }
                        chunks.append(TextChunk(content=sub_content, metadata=metadata))
                        chunk_index += 1
                    else:
                        # 还是太大，按段落切分 + overlap
                        para_chunks = self._split_by_paragraph(sub_content)
                        for i, para_chunk in enumerate(para_chunks):
                            metadata = {
                                **base_metadata,
                                "section": heading,
                                "subsection": sub_heading,
                                "chunk_index": chunk_index,
                                "chunk_part": i + 1,
                            }
                            chunks.append(TextChunk(content=para_chunk, metadata=metadata))
                            chunk_index += 1

        # 更新 total_chunks
        for chunk in chunks:
            chunk.metadata["total_chunks"] = len(chunks)

        return chunks

    def _split_by_heading(self, text: str, level: int) -> List[Dict]:
        """按标题级别切分文本"""
        prefix = "#" * level
        pattern = rf"\n(?={re.escape(prefix)}\s)"

        # 在文本开头加换行，确保第一个章节也能匹配
        text = "\n" + text.lstrip()

        parts = re.split(pattern, text)
        sections = []

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # 提取标题
            heading = ""
            heading_match = re.match(rf"^({re.escape(prefix)}\s+.+?)(?:\n|$)", part)
            if heading_match:
                heading = heading_match.group(1).strip().lstrip("#").strip()

            sections.append({
                "heading": heading,
                "content": part
            })

        return sections if sections else [{"heading": "", "content": text}]

    def _split_by_paragraph(self, text: str) -> List[str]:
        """按段落切分，保留 overlap"""
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # 如果加上这段落不超限，就追加
            if len(current_chunk) + len(para) + 2 <= self.chunk_size * 2:
                current_chunk = current_chunk + "\n\n" + para if current_chunk else para
            else:
                # 当前 chunk 满了
                if current_chunk:
                    chunks.append(current_chunk)

                # 保留 overlap（取上文的尾部）
                if self.chunk_overlap > 0 and current_chunk:
                    overlap_text = current_chunk[-self.chunk_overlap * 2:]  # 字符数 ≈ 2x token 数
                    current_chunk = overlap_text + "\n\n" + para
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _remove_front_matter(self, content: str) -> str:
        """移除 YAML front matter"""
        if content.startswith("---"):
            end_idx = content.find("---", 3)
            if end_idx > 0:
                return content[end_idx + 3:].strip()
        return content
