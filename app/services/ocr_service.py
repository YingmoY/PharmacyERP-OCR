from __future__ import annotations

from dataclasses import dataclass

from app.utils.image_preprocess import preprocess_invoice_image

try:
    # RapidOCR 基于深度学习模型，适合中文票据 OCR 场景
    from rapidocr_onnxruntime import RapidOCR
except ImportError:  # pragma: no cover
    RapidOCR = None


@dataclass
class OCRLine:
    text: str
    score: float
    box: list[list[float]]


class InvoiceOCRService:
    """图片 OCR 服务。"""

    def __init__(self) -> None:
        if RapidOCR is None:
            self.engine = None
        else:
            self.engine = RapidOCR()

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
                lines.append(
                    OCRLine(
                        text=str(text).strip(),
                        score=float(score),
                        box=[[float(v) for v in point] for point in box],
                    )
                )

        raw_text = "\n".join([line.text for line in lines if line.text])

        return {
            "engine": "rapidocr_onnxruntime",
            "line_count": len(lines),
            "raw_text": raw_text,
            "lines": [line.__dict__ for line in lines],
        }
