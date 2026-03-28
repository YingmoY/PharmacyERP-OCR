from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader


class PDFTextExtractService:
    """PDF 文本提取服务。"""

    def extract_text(self, pdf_bytes: bytes) -> dict:
        """按页提取 PDF 文本内容。"""
        reader = PdfReader(BytesIO(pdf_bytes))

        pages: list[dict] = []
        all_text: list[str] = []

        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            pages.append({"page": index, "text": text})
            if text:
                all_text.append(text)

        merged_text = "\n".join(all_text)

        return {
            "page_count": len(reader.pages),
            "pages": pages,
            "raw_text": merged_text,
        }
