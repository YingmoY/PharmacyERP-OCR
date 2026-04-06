from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.models.schemas import (
    AIValidationResult,
    ApiResponse,
    EngineInfo,
    InvoiceFields,
    InvoiceItemDetail,
    InvoiceParseResult,
    ParseMeta,
)
from app.services.ai_validator import AIModelValidatorService
from app.services.invoice_extract_service import InvoiceFieldExtractService
from app.services.ocr_service import InvoiceOCRService
from app.services.pdf_service import PDFTextExtractService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/invoice")

# 服务实例可在进程内复用，减少重复初始化开销
ocr_service = InvoiceOCRService()
pdf_service = PDFTextExtractService()
field_extract_service = InvoiceFieldExtractService()
ai_validator_service = AIModelValidatorService(
    enabled=settings.AI_MODEL_ENABLED,
    endpoint=settings.AI_MODEL_ENDPOINT,
    api_key=settings.AI_MODEL_API_KEY,
    model=settings.AI_MODEL_NAME,
)

IMAGE_SUFFIX = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}

# 文件大小限制 20MB
MAX_FILE_SIZE = 20 * 1024 * 1024


def _build_invoice_fields(fields_dict: dict) -> InvoiceFields:
    """将字典格式的字段转为结构化 InvoiceFields 模型。"""
    items_raw = fields_dict.pop("items", [])
    items = [InvoiceItemDetail(**item) for item in items_raw] if items_raw else []
    return InvoiceFields(items=items, **{k: v for k, v in fields_dict.items() if isinstance(v, str)})


@router.post("/parse", response_model=ApiResponse, summary="解析发票（图片/PDF）")
async def parse_invoice(file: UploadFile = File(...), use_ai: bool = False) -> ApiResponse:
    """统一入口：图片走 OCR，PDF 走文本提取。"""
    filename = file.filename or "unknown"
    suffix = Path(filename).suffix.lower()

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 20MB 限制")

    if suffix == ".pdf":
        parse_result = pdf_service.extract_text(content)
        source_type = "pdf"
        engine_info = EngineInfo(engine="pypdf")
    elif suffix in IMAGE_SUFFIX:
        try:
            parse_result = ocr_service.ocr_image(content)
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        source_type = "image"
        engine_info = EngineInfo(engine=parse_result.get("engine", "unknown"))
    else:
        raise HTTPException(status_code=400, detail="仅支持 PDF 或常见图片格式")

    raw_text = parse_result.get("raw_text", "")
    fields_dict = field_extract_service.extract_fields(raw_text)

    ai_result_model = None
    if use_ai:
        ai_raw = ai_validator_service.validate_and_enrich(raw_text, fields_dict)
        fields_dict = ai_raw.get("fields", fields_dict)
        ai_result_model = AIValidationResult(
            enabled=ai_raw.get("enabled", True),
            validated=ai_raw.get("validated", False),
            message=ai_raw.get("message", ""),
            corrections=ai_raw.get("corrections", []),
            confidence=ai_raw.get("confidence", 0.0),
        )

    invoice_fields = _build_invoice_fields(fields_dict)

    result = InvoiceParseResult(
        file_name=filename,
        file_type=source_type,
        raw_text=raw_text,
        extracted_fields=invoice_fields,
        engine_info=engine_info,
        meta=ParseMeta(
            line_count=parse_result.get("line_count"),
            page_count=parse_result.get("page_count"),
        ),
        ai_result=ai_result_model,
    )

    logger.info("发票解析完成: %s, 字段数: %d", filename, len(fields_dict))
    return ApiResponse(success=True, message="识别成功", data=result.model_dump())
