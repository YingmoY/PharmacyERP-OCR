from fastapi import APIRouter

from app.api.endpoints.health import router as health_router
from app.api.endpoints.invoice import router as invoice_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(invoice_router, tags=["invoice"])
