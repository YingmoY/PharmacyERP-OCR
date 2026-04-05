from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import settings
from app.models.schemas import ApiResponse
from app.services.ai_validator import AIModelValidatorService
from app.services.invoice_extract_service import InvoiceFieldExtractService
from app.services.ocr_service import InvoiceOCRService
from app.services.pdf_service import PDFTextExtractService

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


@router.post("/parse", response_model=ApiResponse, summary="解析发票（图片/PDF）")
async def parse_invoice(file: UploadFile = File(...), use_ai: bool = False) -> ApiResponse:
    """统一入口：图片走 OCR，PDF 走文本提取。"""
    filename = file.filename or "unknown"
    suffix = Path(filename).suffix.lower()

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")

    if suffix == ".pdf":
        parse_result = pdf_service.extract_text(content)
        source_type = "pdf"
        engine_info = {"engine": "pypdf"}
    elif suffix in IMAGE_SUFFIX:
        try:
            parse_result = ocr_service.ocr_image(content)
        except RuntimeError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        source_type = "image"
        engine_info = {"engine": parse_result.get("engine", "unknown")}
    else:
        raise HTTPException(status_code=400, detail="仅支持 PDF 或常见图片格式")

    raw_text = parse_result.get("raw_text", "")
    fields = field_extract_service.extract_fields(raw_text)

    ai_result = None
    if use_ai:
        ai_result = ai_validator_service.validate_and_enrich(raw_text, fields)
        fields = ai_result.get("fields", fields)

    response_payload = {
        "file_name": filename,
        "file_type": source_type,
        "raw_text": raw_text,
        "extracted_fields": fields,
        "engine_info": engine_info,
        "meta": {
            "line_count": parse_result.get("line_count"),
            "page_count": parse_result.get("page_count"),
        },
        "ai_result": ai_result,
    }

    return ApiResponse(success=True, message="识别成功", data=response_payload)
