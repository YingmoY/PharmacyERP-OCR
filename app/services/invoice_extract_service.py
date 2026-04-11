from __future__ import annotations

import re
from typing import Pattern


def _rebuild_from_values_block(block: str) -> str:
    """从 PDF 值块重建结构化文本。

    值块通常包含按原始排列顺序出现的字段值，
    如 "发票号码：... 日期：... 买方名 卖方名 税号 金额 ..." 等。
    """
    lines: list[str] = []

    # 发票号码
    m = re.search(r"发票号码\s*[:：]\s*(\d{8,20})", block)
    if m:
        lines.append(f"发票号码：{m.group(1)}")

    # 日期
    m = re.search(r"开票日期\s*[:：]\s*(\d{4}年\d{1,2}月\d{1,2}日)", block)
    if m:
        lines.append(f"开票日期：{m.group(1)}")

    # 税号（中国统一社会信用代码包含字母，纯数字的是发票号码）
    tax_ids = [t for t in re.findall(r"([A-Za-z0-9]{15,20})", block) if re.search(r"[A-Za-z]", t)]

    # 金额（¥ 后面的数字）
    amounts = re.findall(r"[¥￥]\s*(\d+(?:\.\d{1,2})?)", block)

    # 大写金额
    m = re.search(r"([\u58f9\u8d30\u53c1\u8086\u4f0d\u9646\u67d2\u634c\u7396\u62fe\u4f70\u4edf\u4e07\u4ebf\u5706\u89d2\u5206\u6574\u2205\u25cb]{4,})", block)
    total_words = m.group(1) if m else None

    # 明细行位置（用于限定人名搜索范围）
    item_pos = len(block)
    item_m = re.search(r"\*(.+?)\*", block)
    if item_m:
        item_pos = item_m.start()

    # 从值块中提取人名和公司名
    # 在明细行之前寻找中文名称
    pre_item_block = block[:item_pos]
    all_cn = re.findall(r"([\u4e00-\u9fa5]{2,30})", pre_item_block)

    skip_words = {"发票号码", "开票日期", "统一社会信用代码", "纳税人识别号", "购买方", "销售方",
                  "名称", "项目名称", "规格型号", "价税合计", "备注", "开票人", "收款人", "复核",
                  "合计", "大写", "小写"}
    filtered = [n for n in all_cn if n not in skip_words and len(n) >= 2]

    company_keys = ("公司", "有限", "企业", "集团", "商行", "药房", "药店", "医院", "诊所")
    company_names = [n for n in filtered if any(k in n for k in company_keys)]

    # 人名：2-4个汉字，非大写金额字符，排除商品/行业名称
    noise = ("餐饮", "服务", "餐费", "药品", "医疗", "咨询", "技术", "角伍", "圆玖")
    person_names = [
        n for n in filtered
        if 2 <= len(n) <= 4
        and n not in company_names
        and not any(k in n for k in noise)
        and not re.fullmatch(r"[\u58f9\u8d30\u53c1\u8086\u4f0d\u9646\u67d2\u634c\u7396\u62fe\u4f70\u4edf\u4e07\u4ebf\u5706\u89d2\u5206\u6574]+", n)
    ]

    # 去重保序
    seen: set[str] = set()
    unique_persons: list[str] = []
    for p in person_names:
        if p not in seen:
            seen.add(p)
            unique_persons.append(p)

    # 第一个人名 → 购买方，公司 → 销售方
    if unique_persons:
        lines.append("购买方信息")
        lines.append(f"名称：{unique_persons[0]}")
    if company_names:
        lines.append("销售方信息")
        lines.append(f"名称：{company_names[0]}")
    if tax_ids:
        lines.append(f"销售方信息")
        lines.append(f"统一社会信用代码/纳税人识别号：{tax_ids[0]}")

    # 金额重建
    if len(amounts) >= 3:
        lines.append(f"合 ¥{amounts[0]} ¥{amounts[1]}")
        lines.append(f"（小写）¥{amounts[2]}")
    elif len(amounts) >= 1:
        lines.append(f"（小写）¥{amounts[-1]}")

    if total_words:
        lines.append(f"价税合计（大写） {total_words}")

    # 明细行
    if item_m:
        lines.append(block[item_m.start():].split("\n")[0])

    # 开票人 → 最后一个人名
    if len(unique_persons) >= 2:
        lines.append(f"开票人：{unique_persons[-1]}")
    elif len(unique_persons) == 1 and company_names:
        # 只有一个人名时同时作为购买方和开票人
        pass

    return "\n".join(lines) if lines else ""


class InvoiceFieldExtractService:
    """基于规则的发票字段精细化抽取服务。

    覆盖中国增值税普通发票（含电子发票）的主要字段。
    采用「先分区再匹配」策略，适应 OCR 多行拆分的实际输出格式。
    """

    def __init__(self) -> None:
        self._build_patterns()

    def _build_patterns(self) -> None:
        """构建正则提取规则。"""
        # ---- 发票头部 ----
        self.title_patterns: list[Pattern[str]] = [
            re.compile(r"(增值税电子普通发票|增值税普通发票|增值税专用发票)"),
            re.compile(r"电子发票[（(]普通发票[)）]"),
            re.compile(r"电子发[^\u4e00-\u9fa5]*[（(]?普[^\u4e00-\u9fa5]*发票[)）]?"),
            re.compile(r"(普通发票|专用发票)"),
        ]
        self.number_patterns = [
            re.compile(r"发票号码\s*[:：]?\s*(\d{8,20})"),
            re.compile(r"发票号\s*[:：]?\s*(\d{8,20})"),
            re.compile(r"号码\s*[:：]?\s*(\d{8,20})"),
        ]
        self.code_patterns = [
            re.compile(r"发票代码\s*[:：]?\s*(\d{10,12})"),
            re.compile(r"代码\s*[:：]?\s*(\d{10,12})"),
        ]
        self.date_patterns = [
            re.compile(r"开.?日期\s*[:：]?\s*(\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日)"),
            re.compile(r"开.?日期\s*[:：]?\s*(\d{4}[\-/]\d{1,2}[\-/]\d{1,2})"),
            re.compile(r"日\s*期\s*[:：]?\s*(\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日)"),
        ]
        self.check_code_pattern = re.compile(r"校验码\s*[:：]?\s*(\d[\d\s]{15,})")
        self.machine_number_pattern = re.compile(r"机器编号\s*[:：]?\s*(\d{6,12})")

        # ---- 名称/税号通用模式 ----
        self.name_pattern = re.compile(r"名\s*称\s*[:：]\s*([\u4e00-\u9fa5A-Za-z0-9（）()\-\s]{2,50})")
        self.tax_id_pattern = re.compile(r"(?:统一社会信用代?码|纳税人识别号)\s*[/:：]?\s*纳税人识别号\s*[:：]?\s*([A-Za-z0-9]{15,20})|(?:统一社会信用[^\u4e00-\u9fa5]*码|纳税人识别号)\s*[/:：]?\s*([A-Za-z0-9]{15,20})")
        self.tax_id_simple = re.compile(r"识别号\s*[:：]?\s*([A-Za-z0-9]{15,20})")
        self.address_phone_pattern = re.compile(r"地\s*址\s*[、,.]?\s*电\s*话\s*[:：]?\s*(.{5,80})")
        self.bank_account_pattern = re.compile(r"开户行及账号\s*[:：]?\s*(.{5,80})")

        # ---- 金额 ----
        self.total_patterns = [
            re.compile(r"[（(]小写[)）]\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"小写\s*[)）]?\s*[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"价税合计.*?[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
        ]
        self.amount_patterns = [
            re.compile(r"合\s*计?\s+[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"金\s*额\s*合计\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"合\s*[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
        ]
        self.tax_patterns = [
            re.compile(r"合\s*计?\s+[¥￥]?\s*\d+(?:\.\d{1,2})?\s+[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"税\s*额\s*合计\s*[¥￥]?\s*(\d+(?:\.\d{1,2})?)"),
            re.compile(r"合\s*[¥￥]?\s*\d+(?:\.\d{1,2})?\s+[¥￥]\s*(\d+(?:\.\d{1,2})?)"),
        ]
        self.total_words_patterns = [
            re.compile(r"[（(]大写[)）]\s*([\u4e00-\u9fa5⊗⑧]+)"),
            re.compile(r"大写\s*[)）]?\s*([\u4e00-\u9fa5⊗⑧]+)"),
            re.compile(r"价税合计\s*[（(]大写[)）]\s*([\u4e00-\u9fa5⊗⑧]+)"),
        ]

        # ---- 签章 ----
        self.drawer_pattern = re.compile(r"开.?人\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})")
        self.payee_pattern = re.compile(r"收\s*款\s*人\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})")
        self.reviewer_pattern = re.compile(r"复\s*核\s*[:：]?\s*([\u4e00-\u9fa5]{2,8})")
        self.remarks_pattern = re.compile(r"备\s*注\s*[:：]?\s*(.{1,200}?)(?=收款人|复核|开.?人|$)", re.DOTALL)

        # ---- 商品明细行 ----
        self.item_pattern = re.compile(
            r"\*(.+?)\*(.+?)\s+"
            r"([\u4e00-\u9fa5A-Za-z0-9]*)\s*"
            r"([\u4e00-\u9fa5A-Za-z]*)\s+"
            r"(\d+(?:\.\d+)?)\s+"
            r"(\d+(?:\.\d+)?)\s+"
            r"(\d+(?:\.\d+)?)\s+"
            r"(\d+(?:\.\d+)?%?)\s+"
            r"(\d+(?:\.\d+)?)"
        )
        self.item_pattern_simple = re.compile(
            r"\*(.+?)\*(.+?)\s+"
            r"(\d+(?:\.\d+)?%)"   # 税率（必须带%）
            r".*?"
            r"(\d+(?:\.\d{1,2})?)\s*"  # 金额
            r"(\d+(?:\.\d{1,2})?)"  # 税额
        )
        # 最宽松的明细匹配：仅提取分类和名称
        self.item_pattern_loose = re.compile(
            r"\*(.+?)\*(.+?)(?:\s|$)"
        )

    def extract_fields(self, raw_text: str) -> dict[str, str | list]:
        """从原始文本中抽取发票关键字段。"""
        # 对 PDF 提取的文本做拼接修复
        raw_text = self._fix_pdf_concatenated(raw_text or "")
        clean = self._normalize_text(raw_text)
        original = raw_text.strip()
        fields: dict[str, str | list] = {}

        # 发票标题
        for p in self.title_patterns:
            m = p.search(original) or p.search(clean)
            if m:
                fields["invoice_title"] = m.group(0).strip()
                break
        if "invoice_title" not in fields:
            if re.search(r"普通发票|普[^\u4e00-\u9fa5]*发票", clean) or "普通" in clean and "发票" in clean:
                fields["invoice_title"] = "电子发票(普通发票)"
            elif "专用发票" in clean:
                fields["invoice_title"] = "增值税专用发票"
            elif re.search(r"电子发.{0,4}发票|发票", clean):
                fields["invoice_title"] = "发票"

        # 发票基本信息
        fields.update(self._match_first(self.number_patterns, original, clean, "invoice_number"))
        fields.update(self._match_first(self.code_patterns, original, clean, "invoice_code"))
        fields.update(self._match_first(self.date_patterns, original, clean, "issue_date"))

        m = self.check_code_pattern.search(original) or self.check_code_pattern.search(clean)
        if m:
            fields["check_code"] = m.group(1).replace(" ", "")
        m = self.machine_number_pattern.search(original) or self.machine_number_pattern.search(clean)
        if m:
            fields["machine_number"] = m.group(1).strip()

        # 购买方/销售方字段抽取（分区策略）
        buyer_fields, seller_fields = self._extract_buyer_seller(original)
        fields.update(buyer_fields)
        fields.update(seller_fields)

        # 金额
        fields.update(self._match_first(self.total_patterns, original, clean, "total_amount"))
        fields.update(self._match_first(self.amount_patterns, original, clean, "amount_without_tax"))
        fields.update(self._match_first(self.tax_patterns, original, clean, "tax_amount"))
        fields.update(self._match_first(self.total_words_patterns, original, clean, "total_amount_words"))

        # 签章人员
        m = self.drawer_pattern.search(clean)
        if m:
            fields["drawer"] = m.group(1).strip()
        m = self.payee_pattern.search(clean)
        if m:
            fields["payee"] = m.group(1).strip()
        m = self.reviewer_pattern.search(clean)
        if m:
            fields["reviewer"] = m.group(1).strip()

        # 备注
        m = self.remarks_pattern.search(clean)
        if m:
            remark = m.group(1).strip()
            if remark and remark not in ("备", "注"):
                fields["remarks"] = remark

        # 商品明细行
        items = self._extract_items(original, clean)
        if items:
            fields["items"] = items

        # 后处理
        if "issue_date" in fields and isinstance(fields["issue_date"], str):
            fields["issue_date"] = self._normalize_date(fields["issue_date"])
        # 清除无效值（标签误识别）
        _invalid = {"名称", "名称：", "发票号码", "发票号码：", "开票人", "备注"}
        for key in list(fields.keys()):
            val = fields[key]
            if isinstance(val, str) and val.strip() in _invalid:
                del fields[key]
        return fields

    def _extract_buyer_seller(self, text: str) -> tuple[dict, dict]:
        """基于文本分区提取购买方和销售方信息。

        策略：找到分界标志（购买方信息/销售方信息），按行位置分区。
        """
        lines = text.split("\n")
        buyer_info: dict[str, str] = {}
        seller_info: dict[str, str] = {}

        # 找到分区marker
        buyer_zone_start = -1
        seller_zone_start = -1
        for i, line in enumerate(lines):
            if re.search(r"购\s*买\s*方", line):
                buyer_zone_start = i
            if re.search(r"销\s*售\s*方|销\s*[書书]\s*方", line):
                seller_zone_start = i

        # 收集每个区间的「名称」和「识别号」出现
        _label_words = {"名称", "项目名称", "规格型号", "名称：", "发票号码"}
        names: list[tuple[int, str]] = []
        tax_ids: list[tuple[int, str]] = []
        for i, line in enumerate(lines):
            nm = self.name_pattern.search(line)
            if nm:
                val = nm.group(1).strip()
                if val and val not in _label_words:
                    names.append((i, val))
            # 税号匹配
            tm = self.tax_id_pattern.search(line)
            if tm:
                tax_ids.append((i, (tm.group(1) or tm.group(2)).strip()))
            else:
                tm = self.tax_id_simple.search(line)
                if tm:
                    tax_ids.append((i, tm.group(1).strip()))

        # 按出现顺序分配：第一个名称通常是购买方，第二个是销售方
        if len(names) >= 2:
            buyer_info["buyer_name"] = names[0][1]
            seller_info["seller_name"] = names[1][1]
        elif len(names) == 1:
            name_val = names[0][1]
            name_line_idx = names[0][0]
            # 判断名称属于哪个区域
            if seller_zone_start >= 0 and name_line_idx >= seller_zone_start:
                seller_info["seller_name"] = name_val
            elif "公司" in name_val or "企业" in name_val or "有限" in name_val:
                seller_info["seller_name"] = name_val
            else:
                buyer_info["buyer_name"] = name_val

        # 税号按区域分配
        if len(tax_ids) >= 2:
            buyer_info["buyer_tax_id"] = tax_ids[0][1]
            seller_info["seller_tax_id"] = tax_ids[1][1]
        elif len(tax_ids) == 1:
            tid_val = tax_ids[0][1]
            tid_line_idx = tax_ids[0][0]
            if seller_zone_start >= 0 and tid_line_idx >= seller_zone_start:
                seller_info["seller_tax_id"] = tid_val
            elif buyer_zone_start >= 0 and tid_line_idx >= buyer_zone_start and (seller_zone_start < 0 or tid_line_idx < seller_zone_start):
                buyer_info["buyer_tax_id"] = tid_val
            else:
                seller_info["seller_tax_id"] = tid_val

        return buyer_info, seller_info

    def _extract_items(self, multiline: str, clean: str) -> list[dict]:
        """提取商品明细行列表。"""
        items: list[dict] = []
        for m in self.item_pattern.finditer(multiline):
            items.append({
                "category": m.group(1).strip(), "name": m.group(2).strip(),
                "spec": m.group(3).strip(), "unit": m.group(4).strip(),
                "quantity": m.group(5).strip(), "unit_price": m.group(6).strip(),
                "amount": m.group(7).strip(), "tax_rate": m.group(8).strip(),
                "tax_amount": m.group(9).strip(),
            })
        if not items:
            for m in self.item_pattern.finditer(clean):
                items.append({
                    "category": m.group(1).strip(), "name": m.group(2).strip(),
                    "spec": m.group(3).strip(), "unit": m.group(4).strip(),
                    "quantity": m.group(5).strip(), "unit_price": m.group(6).strip(),
                    "amount": m.group(7).strip(), "tax_rate": m.group(8).strip(),
                    "tax_amount": m.group(9).strip(),
                })
        if not items:
            for m in self.item_pattern_simple.finditer(clean):
                items.append({
                    "category": m.group(1).strip(), "name": m.group(2).strip(),
                    "tax_rate": m.group(3).strip(), "amount": m.group(4).strip(),
                    "tax_amount": m.group(5).strip(),
                })
        if not items:
            for m in self.item_pattern_loose.finditer(clean):
                items.append({
                    "category": m.group(1).strip(), "name": m.group(2).strip(),
                })
        return items

    @staticmethod
    def _match_first(patterns: list[Pattern[str]], text1: str, text2: str, field: str) -> dict:
        for p in patterns:
            m = p.search(text1) or p.search(text2)
            if m:
                val = m.group(1).strip()
                if val:
                    return {field: val}
        return {}

    @staticmethod
    def _normalize_text(raw_text: str) -> str:
        return re.sub(r"\s+", " ", raw_text or "").strip()

    @staticmethod
    def _fix_pdf_concatenated(text: str) -> str:
        """修复 PDF 提取中常见的标签值分离和数值拼接问题。

        很多发票 PDF 中标签在一层，数值在另一层，pypdf 提取后标签值分离。
        本方法通过识别「标签空值」+「后续值块」的模式来重建结构化文本。
        """
        # 拆分 "261220000003664512912026年03月25日" → 发票号码 + 日期
        m = re.search(r"(\d{16,20})(\d{4}年\d{1,2}月\d{1,2}日)", text)
        if m:
            text = text.replace(m.group(0), f"发票号码：{m.group(1)}\n开票日期：{m.group(2)}")

        # 拆分拼接数值 "211.2712.68211.271" → "211.27 12.68 211.27 1"
        text = re.sub(
            r"(\d+\.\d{2})(\d+\.\d{2})(\d+\.\d+)(\d+)",
            r"\1 \2 \3 \4",
            text,
        )

        # 检测 PDF 标签值分离模式：如果存在「开票人：」后跟实际数据块的结构
        if re.search(r"开.?人\s*[:：]\s*\n", text):
            # 找到标签块结束、值块开始的位置
            parts = re.split(r"(开.?人\s*[:：]\s*\n)", text, maxsplit=1)
            if len(parts) >= 3:
                values_block = parts[2].strip()
                # 从值块中提取各字段并重建结构化文本
                rebuilt = _rebuild_from_values_block(values_block)
                if rebuilt:
                    # 保留发票标题等从标签块能提取的信息
                    text = parts[0] + "\n" + rebuilt

        return text

    @staticmethod
    def _normalize_date(date_str: str) -> str:
        date_str = date_str.replace(" ", "")
        m = re.match(r"(\d{4})\s*[年\-/]\s*(\d{1,2})\s*[月\-/]\s*(\d{1,2})\s*日?", date_str)
        if m:
            return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        return date_str
