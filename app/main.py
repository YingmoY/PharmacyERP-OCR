from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings

# 初始化 FastAPI 应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="发票 OCR 与 PDF 内容提取服务",
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["root"])
def root() -> dict:
    """服务根路由，用于快速确认服务可用。"""
    return {"message": "PharmacyERP-OCR service is running"}
