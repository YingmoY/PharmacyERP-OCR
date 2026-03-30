from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.utils.image_preprocess import preprocess_invoice_image

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:  # pragma: no cover
    RapidOCR = None

# 低于此分数的行视作噪声丢弃
_CONFIDENCE_THRESHOLD = 0.55


@dataclass
class OCRLine:
    text: str
    score: float
    box: list[list[float]] = field(default_factory=list)

    @property
    def center_y(self) -> float:
        """计算文本行纵向中心，用于排序。"""
        if not self.box:
            return 0.0
        return sum(p[1] for p in self.box) / len(self.box)

    @property
    def center_x(self) -> float:
        if not self.box:
            return 0.0
        return sum(p[0] for p in self.box) / len(self.box)


class InvoiceOCRService:
    """图片 OCR 服务，支持预处理→识别→后处理全流程。"""

    def __init__(self) -> None:
        if RapidOCR is None:
            self.engine = None
        else:
            self.engine = RapidOCR()

    # ------------------------------------------------------------------
    # public
    # ------------------------------------------------------------------

    def ocr_image(self, image_bytes: bytes) -> dict:
        """识别图片中的文本并返回结构化结果。"""
        if self.engine is None:
            raise RuntimeError(
                "未安装 rapidocr-onnxruntime，请先安装依赖后再调用图片 OCR"
            )

        processed_image = preprocess_invoice_image(image_bytes)
        result, _ = self.engine(processed_image)

        lines: list[OCRLine] = []
        if result:
            for item in result:
                box, text, score = item
                line = OCRLine(
                    text=str(text).strip(),
                    score=float(score),
                    box=[[float(v) for v in point] for point in box],
                )
                lines.append(line)

        # 置信度过滤
        lines = [l for l in lines if l.score >= _CONFIDENCE_THRESHOLD]

        # 按照从上到下、从左到右排序保证阅读顺序
        lines = self._sort_lines(lines)

        # 文本后处理：修正常见 OCR 错误
        for line in lines:
            line.text = self._postprocess_text(line.text)

        raw_text = "\n".join(l.text for l in lines if l.text)

        return {
            "engine": "rapidocr_onnxruntime",
            "line_count": len(lines),
            "raw_text": raw_text,
            "lines": [
                {"text": l.text, "score": l.score, "box": l.box}
                for l in lines
            ],
        }

    # ------------------------------------------------------------------
    # private
    # ------------------------------------------------------------------

    @staticmethod
    def _sort_lines(lines: list[OCRLine], row_tolerance: float = 15.0) -> list[OCRLine]:
        """将 OCR 行按阅读顺序排列：先纵向分行，再横向排序。"""
        if not lines:
            return lines
        # 按 center_y 排序
        lines.sort(key=lambda l: l.center_y)
        rows: list[list[OCRLine]] = []
        current_row: list[OCRLine] = [lines[0]]
        for line in lines[1:]:
            if abs(line.center_y - current_row[0].center_y) < row_tolerance:
                current_row.append(line)
            else:
                rows.append(current_row)
                current_row = [line]
        rows.append(current_row)
        sorted_lines: list[OCRLine] = []
        for row in rows:
            row.sort(key=lambda l: l.center_x)
            sorted_lines.extend(row)
        return sorted_lines

    @staticmethod
    def _postprocess_text(text: str) -> str:
        """修正 OCR 常见误识别字符。"""
        # 日期中的常见错误
        text = text.replace("曰", "日")
        # 金额符号修正
        text = text.replace("¥", "¥").replace("Y", "¥") if text.startswith("Y") and len(text) > 1 and text[1].isdigit() else text
        # 去掉零宽字符
        text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
        # 修正常见数字/字母 OCR 错误
        replacements = {
            "O元": "0元", "l元": "1元",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        return text.strip()
