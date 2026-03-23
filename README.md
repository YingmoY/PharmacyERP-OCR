# PharmacyERP-OCR

面向发票识别的 RESTful API 服务。

## 项目目标

- 接收外部上传的发票文件（图片或 PDF）
- 图片发票走 OCR 识别流程
- PDF 发票走文本提取流程
- 可选调用外部 AI 大模型进行信息校验（当前仅预留框架）

## 当前阶段

当前版本完成了基础服务骨架，后续会逐步补全 OCR、PDF 解析和结构化提取。

## 目录结构

```text
app/
  api/
  core/
  models/
sample/
```

## 快速启动

1. 安装依赖
2. 启动服务

```bash
uvicorn app.main:app --reload
```
