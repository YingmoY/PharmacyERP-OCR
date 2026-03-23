from typing import Any

from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    """统一 API 返回结构。"""

    success: bool = Field(..., description="是否成功")
    message: str = Field("", description="返回信息")
    data: Any | None = Field(default=None, description="业务数据")
