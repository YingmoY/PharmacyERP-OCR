# PharmacyERP-OCR

面向药企 ERP 的发票识别 RESTful API 服务。

## 功能概述

- **图片发票 OCR**：基于 RapidOCR + OpenCV 多阶段预处理（放大/去印章/矫正/CLAHE/二值化/形态学），支持 JPG/PNG/BMP/TIFF/WebP 格式
- **PDF 发票提取**：基于 pypdf 的文本及表格提取，自动清洗噪声字符
- **精细化字段抽取**：正则规则覆盖发票全部主要字段（发票号码、日期、购/销方信息、金额、商品明细行等）
- **AI 大模型校验**：支持 OpenAI 兼容接口，自动校验与补全识别结果
- **结构化响应**：完整的 Pydantic 数据模型，便于前端对接

## 目录结构

```text
app/
  api/            # 路由与接口
  core/           # 配置管理
  models/         # Pydantic 数据模型
  services/       # 业务服务（OCR/PDF/字段抽取/AI校验）
  utils/          # 图片预处理工具
sample/           # 测试用发票样本
```

## 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --reload
```

## 发票解析接口

- **路径**：`POST /api/v1/invoice/parse`
- **参数**：
  - `file`：发票文件（PDF / JPG / PNG 等，最大 20MB）
  - `use_ai`：是否启用 AI 校验（默认 `false`）
- **返回字段**：`invoice_title`, `invoice_number`, `issue_date`, `buyer_name`, `buyer_tax_id`, `seller_name`, `seller_tax_id`, `total_amount`, `tax_amount`, `items` 等

## AI 校验配置

在 `.env` 文件中设置：

```dotenv
AI_MODEL_ENABLED=true
AI_MODEL_ENDPOINT=https://api.openai.com/v1
AI_MODEL_API_KEY=sk-xxx
AI_MODEL_NAME=gpt-4o-mini
```

## 健康检查

```
GET /api/v1/health
```

示例：

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/invoice/parse?use_ai=false" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample/发票.jpg"
```
