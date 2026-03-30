from __future__ import annotations

import re
from io import BytesIO

from pypdf import PdfReader


class PDFTextExtractService:
    """PDF 文本提取服务，支持逐页提取及表格区域解析。"""

    def extract_text(self, pdf_bytes: bytes) -> dict:
        """按页提取 PDF 文本内容，并尝试解析表格行。"""
        reader = PdfReader(BytesIO(pdf_bytes))

        pages: list[dict] = []
        all_text: list[str] = []

        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            # 尝试提取表格
            tables = self._extract_tables_from_page(page)
            pages.append({
                "page": index,
                "text": text,
                "tables": tables,
            })
            if text:
                all_text.append(text)

        merged_text = "\n".join(all_text)
        # 后处理：清理 PDF 提取中常见的多余空白和乱码
        merged_text = self._clean_pdf_text(merged_text)

        return {
            "page_count": len(reader.pages),
            "pages": pages,
            "raw_text": merged_text,
        }

    @staticmethod
    def _extract_tables_from_page(page) -> list[list[list[str]]]:
        """尝试从 pypdf 页面提取表格数据。

        pypdf 2.x+ 内置 extract_tables 支持。如果不支持或无表格则返回空列表。
        """
        tables: list[list[list[str]]] = []
        # 部分 pypdf 版本可通过 page.extract_tables() 获取。
        # 若不可用则回退到空列表。
        extract_fn = getattr(page, "extract_tables", None)
        if callable(extract_fn):
            try:
                raw_tables = extract_fn()
                for table in raw_tables:
                    cleaned = [
                        [cell.strip() if isinstance(cell, str) else (cell or "")
                         for cell in row]
                        for row in table
                    ]
                    tables.append(cleaned)
            except Exception:
                pass
        return tables

    @staticmethod
    def _clean_pdf_text(text: str) -> str:
        """清理 PDF 提取中的常见噪声。"""
        # 去除零宽字符
        text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
        # 合并连续空行为单个换行
        text = re.sub(r"\n{3,}", "\n\n", text)
        # 修正 PDF 中常见的空格断字
        text = re.sub(r"(\d)\s+(\d)", r"\1\2", text)
        return text.strip()
