from typing import Any

from pydantic import BaseModel, Field


class InvoiceItemDetail(BaseModel):
    """商品明细行。"""

    category: str = Field("", description="分类简称")
    name: str = Field("", description="项目名称")
    spec: str = Field("", description="规格型号")
    unit: str = Field("", description="单位")
    quantity: str = Field("", description="数量")
    unit_price: str = Field("", description="单价")
    amount: str = Field("", description="金额")
    tax_rate: str = Field("", description="税率")
    tax_amount: str = Field("", description="税额")


class InvoiceFields(BaseModel):
    """发票结构化字段。"""

    invoice_title: str = Field("", description="发票类型标题")
    invoice_code: str = Field("", description="发票代码")
    invoice_number: str = Field("", description="发票号码")
    check_code: str = Field("", description="校验码")
    machine_number: str = Field("", description="机器编号")
    issue_date: str = Field("", description="开票日期")

    buyer_name: str = Field("", description="购买方名称")
    buyer_tax_id: str = Field("", description="购买方纳税人识别号")
    buyer_address_phone: str = Field("", description="购买方地址电话")
    buyer_bank_account: str = Field("", description="购买方开户行及账号")

    seller_name: str = Field("", description="销售方名称")
    seller_tax_id: str = Field("", description="销售方纳税人识别号")
    seller_address_phone: str = Field("", description="销售方地址电话")
    seller_bank_account: str = Field("", description="销售方开户行及账号")

    amount_without_tax: str = Field("", description="合计金额（不含税）")
    tax_amount: str = Field("", description="合计税额")
    total_amount: str = Field("", description="价税合计（小写）")
    total_amount_words: str = Field("", description="价税合计（大写）")

    payee: str = Field("", description="收款人")
    reviewer: str = Field("", description="复核")
    drawer: str = Field("", description="开票人")
    remarks: str = Field("", description="备注")

    items: list[InvoiceItemDetail] = Field(default_factory=list, description="商品明细行")


class EngineInfo(BaseModel):
    """识别引擎信息。"""

    engine: str = Field("", description="使用的引擎名称")


class ParseMeta(BaseModel):
    """解析元信息。"""

    line_count: int | None = Field(None, description="OCR 识别行数")
    page_count: int | None = Field(None, description="PDF 页数")


class AIValidationResult(BaseModel):
    """AI 校验结果。"""

    enabled: bool = Field(False, description="是否启用")
    validated: bool = Field(False, description="是否完成校验")
    message: str = Field("", description="校验消息")
    corrections: list[str] = Field(default_factory=list, description="修正说明")
    confidence: float = Field(0.0, description="置信度")


class InvoiceParseResult(BaseModel):
    """发票解析完整结果。"""

    file_name: str = Field("", description="文件名")
    file_type: str = Field("", description="文件类型 (image/pdf)")
    raw_text: str = Field("", description="原始识别文本")
    extracted_fields: InvoiceFields = Field(default_factory=InvoiceFields, description="结构化字段")
    engine_info: EngineInfo = Field(default_factory=EngineInfo, description="引擎信息")
    meta: ParseMeta = Field(default_factory=ParseMeta, description="元信息")
    ai_result: AIValidationResult | None = Field(None, description="AI 校验结果")


class ApiResponse(BaseModel):
    """统一 API 返回结构。"""

    success: bool = Field(..., description="是否成功")
    message: str = Field("", description="返回信息")
    data: Any | None = Field(default=None, description="业务数据")
