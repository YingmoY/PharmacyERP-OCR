import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="发票 OCR 与 PDF 内容提取服务",
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """全局异常捕获，避免暴露内部堆栈。"""
    logging.getLogger(__name__).error("未处理异常: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "服务内部错误", "data": None},
    )


@app.get("/", tags=["root"])
def root() -> dict:
    """服务根路由，用于快速确认服务可用。"""
    return {"message": "PharmacyERP-OCR service is running"}
