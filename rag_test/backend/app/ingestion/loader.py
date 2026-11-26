# -*- coding: utf-8 -*-
"""
文档加载器
从 raw_docs/ 目录加载 Markdown 文件
"""

import json
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class Document:
    """文档数据类"""
    page_content: str
    metadata: Dict = field(default_factory=dict)


class MarkdownLoader:
    """
    Markdown 文档加载器
    从 raw_docs/ 目录加载所有 Markdown 文件
    """

    def __init__(self, docs_dir: str):
        self.docs_dir = Path(docs_dir)

    def load(self, category_filter: Optional[str] = None) -> List[Document]:
        """
        加载所有 Markdown 文档

        Args:
            category_filter: 可选的分类过滤器

        Returns:
            Document 列表
        """
        documents = []

        if not self.docs_dir.exists():
            raise FileNotFoundError(f"文档目录不存在: {self.docs_dir}")

        # 遍历所有 .md 文件
        md_files = list(self.docs_dir.rglob("*.md"))

        for md_file in md_files:
            # 跳过元数据文件和设计文档
            if md_file.name.startswith("_") or md_file.parent.name == "docs":
                continue

            # 分类过滤
            if category_filter:
                if category_filter not in str(md_file.relative_to(self.docs_dir)):
                    continue

            try:
                content = md_file.read_text(encoding="utf-8")
                metadata = self._extract_metadata(md_file, content)

                documents.append(Document(
                    page_content=content,
                    metadata=metadata
                ))
            except Exception as e:
                print(f"⚠️  跳过文件 {md_file}: {e}")
                continue

        print(f"📄 加载了 {len(documents)} 个文档 (from {self.docs_dir})")
        return documents

    def _extract_metadata(self, file_path: Path, content: str) -> Dict:
        """从文件和内容中提取元数据"""
        metadata = {
            "source": str(file_path),
            "filename": file_path.name,
        }

        # 从路径提取分类
        try:
            rel_path = file_path.relative_to(self.docs_dir)
            parts = rel_path.parts
            if len(parts) >= 2:
                metadata["category"] = parts[0]
            else:
                metadata["category"] = "root"
        except ValueError:
            metadata["category"] = "unknown"

        # 从 front matter 提取信息
        if content.startswith("---"):
            end_idx = content.find("---", 3)
            if end_idx > 0:
                front_matter = content[3:end_idx].strip()
                for line in front_matter.split("\n"):
                    if ":" in line:
                        key, value = line.split(":", 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        if key in ("title", "category", "source_url"):
                            metadata[key] = value

        # 确保有 title
        if "title" not in metadata:
            metadata["title"] = file_path.stem

        return metadata

    def load_metadata(self) -> List[Dict]:
        """加载 _metadata.json 中的元数据"""
        metadata_file = self.docs_dir / "_metadata.json"
        if metadata_file.exists():
            with open(metadata_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("pages", [])
        return []


if __name__ == "__main__":
    # 测试
    loader = MarkdownLoader("../../raw_docs")
    docs = loader.load()
    print(f"\n前 3 个文档:")
    for doc in docs[:3]:
        print(f"  - {doc.metadata.get('title', 'N/A')}")
        print(f"    分类: {doc.metadata.get('category', 'N/A')}")
        print(f"    长度: {len(doc.page_content)} 字符")
