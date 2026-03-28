# PharmacyERP-OCR

面向发票识别的 RESTful API 服务。

## 项目目标

- 接收外部上传的发票文件（图片或 PDF）
- 图片发票走 OCR 识别流程
- PDF 发票走文本提取流程
- 可选调用外部 AI 大模型进行信息校验（当前仅预留框架）

## 当前阶段

当前版本已支持：

- 图片发票 OCR（基于 RapidOCR + OpenCV 预处理）
- PDF 发票文本提取（基于 pypdf）
- 规则化字段抽取（发票代码、号码、日期、金额等）
- AI 校验接口占位（可选开启）

## 目录结构

```text
app/
  api/
  core/
  models/
  services/
  utils/
sample/
```

## 快速启动

1. 安装依赖
2. 启动服务

```bash
uvicorn app.main:app --reload
```

## 发票解析接口

- 路径：`POST /api/v1/invoice/parse`
- 参数：
  - `file`：发票文件（PDF / JPG / PNG 等）
  - `use_ai`：是否启用 AI 校验（默认 `false`）

示例：

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/invoice/parse?use_ai=false" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample/发票.jpg"
```
