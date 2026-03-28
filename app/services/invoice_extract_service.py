from __future__ import annotations

import re
from typing import Pattern


class InvoiceFieldExtractService:
    """基于规则的发票字段抽取服务。"""

    def __init__(self) -> None:
        # 先用常见正则规则做结构化抽取，后续可替换为模型方式
        self.patterns: dict[str, list[Pattern[str]]] = {
            "invoice_code": [
                re.compile(r"发票代码\s*[:：]?\s*(\d{10,12})"),
                re.compile(r"代码\s*[:：]?\s*(\d{10,12})"),
            ],
            "invoice_number": [
                re.compile(r"发票号码\s*[:：]?\s*(\d{8})"),
                re.compile(r"号码\s*[:：]?\s*(\d{8})"),
            ],
            "issue_date": [
                re.compile(r"开票日期\s*[:：]?\s*([0-9]{4}[年\-/][0-9]{1,2}[月\-/][0-9]{1,2}日?)"),
                re.compile(r"日期\s*[:：]?\s*([0-9]{4}[\-/][0-9]{1,2}[\-/][0-9]{1,2})"),
            ],
            "total_amount": [
                re.compile(r"\(小写\)\s*[¥￥]?\s*([0-9]+(?:\.[0-9]{1,2})?)"),
                re.compile(r"价税合计\s*[¥￥]?\s*([0-9]+(?:\.[0-9]{1,2})?)"),
                re.compile(r"合计\s*[¥￥]?\s*([0-9]+(?:\.[0-9]{1,2})?)"),
            ],
            "tax_amount": [
                re.compile(r"税额\s*[:：]?\s*[¥￥]?\s*([0-9]+(?:\.[0-9]{1,2})?)"),
            ],
            "seller_name": [
                re.compile(r"销售方\s*[:：]?\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]+)"),
            ],
            "buyer_name": [
                re.compile(r"购买方\s*[:：]?\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]+)"),
            ],
        }

    def extract_fields(self, raw_text: str) -> dict[str, str]:
        """从原始文本中抽取发票关键字段。"""
        clean_text = self._normalize_text(raw_text)
        fields: dict[str, str] = {}

        for field_name, field_patterns in self.patterns.items():
            for pattern in field_patterns:
                match = pattern.search(clean_text)
                if match:
                    value = match.group(1).strip()
                    if value:
                        fields[field_name] = value
                        break

        return fields

    @staticmethod
    def _normalize_text(raw_text: str) -> str:
        # 合并空白符，减少 OCR 换行导致的匹配失败
        return re.sub(r"\s+", " ", raw_text or "").strip()
