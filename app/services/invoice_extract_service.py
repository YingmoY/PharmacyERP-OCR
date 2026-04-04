from __future__ import annotations

import re
from typing import Pattern


class InvoiceFieldExtractService:
    """基于规则的发票字段精细化抽取服务。

    覆盖中国增值税普通发票（含电子发票）的主要字段。
    """

    def __init__(self) -> None:
        self._build_patterns()

    def _build_patterns(self) -> None:
        """构建所有字段的正则提取规则。"""
        self.patterns: dict[str, list[Pattern[str]]] = {
            # ---- 发票头部 ----
            "invoice_title": [
                re.compile(r"(增值税电子普通发票|增值税普通发票|增值税专用发票|电子发票[（(]普通发票[)）]|普通发票|专用发票)"),
            ],
            "invoice_code": [
                re.compile(r"发票代码\s*[:：]?\s*(\d{10,12})"),
                re.compile(r"代码\s*[:：]?\s*(\d{10,12})"),
            ],
            "invoice_number": [
                re.compile(r"发票号码\s*[:：]?\s*(\d{8,20})"),
                re.compile(r"发票号\s*[:：]?\s*(\d{8,20})"),
                re.compile(r"号码\s*[:：]?\s*(\d{8,20})"),
                re.compile(r"发票?号码?\s*[:：]?\s*(\d{8,20})"),
            ],
            "check_code": [
                re.compile(r"校验码\s*[:：]?\s*(\d[\d\s]{15,})"),
            ],
            "machine_number": [
                re.compile(r"机器编号\s*[:：]?\s*(\d{6,12})"),
            ],
            "issue_date": [
                re.compile(r"开票日期\s*[:：]?\s*(\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日)"),
                re.compile(r"开票日期\s*[:：]?\s*(\d{4}[\-/]\d{1,2}[\-/]\d{1,2})"),
                re.compile(r"日\s*期\s*[:：]?\s*(\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日)"),
                re.compile(r"日期\s*[:：]?\s*(\d{4}[\-/]\d{1,2}[\-/]\d{1,2})"),
            ],

            # ---- 购买方 ----
            "buyer_name": [
                re.compile(r"购买方[信息]?\s*.*?名\s*称\s*[:：]\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]{2,50})"),
                re.compile(r"购\s*买\s*方\s*[:：]?\s*名称\s*[:：]?\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]{2,50})"),
                re.compile(r"名\s*称\s*[:：]\s*([\u4e00-\u9fa5]{2,30})\s+.*?销售方"),
            ],
            "buyer_tax_id": [
                re.compile(r"购买方.*?(?:统一社会信用代码|纳税人识别号)\s*[:：/]?\s*([A-Za-z0-9]{15,20})"),
                re.compile(r"购.*?识别号\s*[:：]?\s*([A-Za-z0-9]{15,20})"),
            ],
            "buyer_address_phone": [
                re.compile(r"购买方.*?地\s*址\s*[、,.]?\s*电\s*话\s*[:：]?\s*(.{5,80})"),
            ],
            "buyer_bank_account": [
                re.compile(r"购买方.*?开户行及账号\s*[:：]?\s*(.{5,80})"),
            ],

            # ---- 销售方 ----
            "seller_name": [
                re.compile(r"销售方[信息]?\s*.*?名\s*称\s*[:：]\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]{2,50})"),
                re.compile(r"销\s*售\s*方\s*[:：]?\s*名称\s*[:：]?\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]{2,50})"),
                re.compile(r"名\s*称\s*[:：]\s*([\u4e00-\u9fa5]{2,30}(?:公司|企业|商行|店|厂))"),
            ],
            "seller_tax_id": [
                re.compile(r"销售方.*?(?:统一社会信用代码|纳税人识别号)\s*[:：/]?\s*([A-Za-z0-9]{15,20})"),
                re.compile(r"销.*?识别号\s*[:：]?\s*([A-Za-z0-9]{15,20})"),
            ],
            "seller_address_phone": [
                re.compile(r"销售方.*?地\s*址\s*[、,.]?\s*电\s*话\s*[:：]?\s*(.{5,80})"),
            ],
            "seller_bank_account": [
                re.compile(r"销售方.*?开户行及账号\s*[:：]?\s*(.{5,80})"),
            ],

            # ---- 金额 ----
            "amount_without_tax": [
                re.compile(r"合\s*计\s+[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
                re.compile(r"金\s*额\s*合计\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
            ],
            "tax_amount": [
                re.compile(r"合\s*计\s+[¥￥]?\s*\d+(?:\.\d{1,2})?\s+[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
                re.compile(r"税\s*额\s*合计\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
                re.compile(r"税\s*额\s*[:：]?\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
            ],
            "total_amount": [
                re.compile(r"[（(]小写[)）]\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
                re.compile(r"小写\s*[)）]?\s*[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
                re.compile(r"价税合计\s*.*?[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
            ],
            "total_amount_words": [
                re.compile(r"[（(]大写[)）]\s*([\u4e00-\u9fa5⊗⑧]+)"),
                re.compile(r"大写\s*[)）]?\s*([\u4e00-\u9fa5⊗⑧]+)"),
                re.compile(r"价税合计\s*[（(]大写[)）]\s*([\u4e00-\u9fa5⊗⑧]+)"),
            ],

            # ---- 签章 ----
            "payee": [
                re.compile(r"收\s*款\s*人\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})"),
            ],
            "reviewer": [
                re.compile(r"复\s*核\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})"),
            ],
            "drawer": [
                re.compile(r"开\s*票\s*人\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})"),
            ],
            "remarks": [
                re.compile(r"备\s*注\s*[:：]?\s*(.{1,200}?)(?=收款人|复核|开票人|$)", re.DOTALL),
            ],
        }

        # 商品明细行模式（项目名称 / 规格 / 单位 / 数量 / 单价 / 金额 / 税率 / 税额）
        self.item_pattern = re.compile(
            r"\*(.+?)\*(.+?)\s+"  # 分类简称 + 项目名称
            r"([\u4e00-\u9fa5A-Za-z0-9]*)\s*"  # 规格型号（可能为空）
            r"([\u4e00-\u9fa5A-Za-z]*)\s+"  # 单位
            r"(\d+(?:\.\d+)?)\s+"  # 数量
            r"(\d+(?:\.\d+)?)\s+"  # 单价
            r"(\d+(?:\.\d+)?)\s+"  # 金额
            r"(\d+(?:\.\d+)?%?)\s+"  # 税率
            r"(\d+(?:\.\d+)?)"  # 税额
        )

        # 简化的明细行模式（兼容 OCR 行拼接不完整的情况）
        self.item_pattern_simple = re.compile(
            r"\*(.+?)\*(.+?)\s+.*?"
            r"(\d+(?:\.\d{1,2})?)\s+"  # 金额
            r"(\d+(?:\.\d+)?%?)\s+"  # 税率
            r"(\d+(?:\.\d{1,2})?)"  # 税额
        )

    def extract_fields(self, raw_text: str) -> dict[str, str | list]:
        """从原始文本中抽取发票关键字段。"""
        clean_text = self._normalize_text(raw_text)
        # 同时保留原始换行文本，某些模式需要多行匹配
        multiline_text = (raw_text or "").strip()
        fields: dict[str, str | list] = {}

        for field_name, field_patterns in self.patterns.items():
            for pattern in field_patterns:
                # 对于跨行字段先用多行文本匹配
                match = pattern.search(multiline_text) or pattern.search(clean_text)
                if match:
                    value = match.group(1).strip()
                    if value:
                        fields[field_name] = value
                        break

        # 提取商品明细行
        items = self._extract_items(multiline_text, clean_text)
        if items:
            fields["items"] = items

        # 后处理：日期标准化
        if "issue_date" in fields and isinstance(fields["issue_date"], str):
            fields["issue_date"] = self._normalize_date(fields["issue_date"])

        # 后处理：校验码去空格
        if "check_code" in fields and isinstance(fields["check_code"], str):
            fields["check_code"] = fields["check_code"].replace(" ", "")

        return fields

    def _extract_items(self, multiline_text: str, clean_text: str) -> list[dict]:
        """提取商品明细行列表。"""
        items: list[dict] = []
        # 优先使用完整模式
        for m in self.item_pattern.finditer(multiline_text):
            items.append({
                "category": m.group(1).strip(),
                "name": m.group(2).strip(),
                "spec": m.group(3).strip(),
                "unit": m.group(4).strip(),
                "quantity": m.group(5).strip(),
                "unit_price": m.group(6).strip(),
                "amount": m.group(7).strip(),
                "tax_rate": m.group(8).strip(),
                "tax_amount": m.group(9).strip(),
            })
        if not items:
            for m in self.item_pattern.finditer(clean_text):
                items.append({
                    "category": m.group(1).strip(),
                    "name": m.group(2).strip(),
                    "spec": m.group(3).strip(),
                    "unit": m.group(4).strip(),
                    "quantity": m.group(5).strip(),
                    "unit_price": m.group(6).strip(),
                    "amount": m.group(7).strip(),
                    "tax_rate": m.group(8).strip(),
                    "tax_amount": m.group(9).strip(),
                })
        # 如果完整模式没匹配到，用简化模式
        if not items:
            for m in self.item_pattern_simple.finditer(clean_text):
                items.append({
                    "category": m.group(1).strip(),
                    "name": m.group(2).strip(),
                    "amount": m.group(3).strip(),
                    "tax_rate": m.group(4).strip(),
                    "tax_amount": m.group(5).strip(),
                })
        return items

    @staticmethod
    def _normalize_text(raw_text: str) -> str:
        """合并空白符用于单行匹配。"""
        return re.sub(r"\s+", " ", raw_text or "").strip()

    @staticmethod
    def _normalize_date(date_str: str) -> str:
        """统一日期格式为 YYYY-MM-DD。"""
        date_str = date_str.replace(" ", "")
        m = re.match(r"(\d{4})\s*[年\-/]\s*(\d{1,2})\s*[月\-/]\s*(\d{1,2})\s*日?", date_str)
        if m:
            return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        return date_str
