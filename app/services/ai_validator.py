from __future__ import annotations

import json
import logging

import httpx

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """你是一个专业的中国增值税发票识别校验助手。
用户会提供发票的 OCR 原始文本和已通过规则提取的字段 JSON。
请你：
1. 校验已提取字段的正确性，修正明显错误（如数字/日期/名称错误）。
2. 补全遗漏字段，包括但不限于：invoice_title, invoice_code, invoice_number, issue_date, buyer_name, buyer_tax_id, seller_name, seller_tax_id, total_amount, tax_amount, amount_without_tax, drawer, payee, reviewer, items 等。
3. 对于商品明细 items，每条包含 category, name, spec, unit, quantity, unit_price, amount, tax_rate, tax_amount。
4. 仅返回 JSON，不要添加多余解释。返回格式：
{"fields": { ... }, "corrections": ["修正说明1", ...], "confidence": 0.95}"""


class AIModelValidatorService:
    """外部 AI 大模型校验服务，支持 OpenAI 兼容接口。"""

    def __init__(self, enabled: bool, endpoint: str, api_key: str, model: str = "") -> None:
        self.enabled = enabled
        self.endpoint = endpoint.rstrip("/") if endpoint else ""
        self.api_key = api_key
        self.model = model or "gpt-4o-mini"

    def validate_and_enrich(self, raw_text: str, fields: dict) -> dict:
        """调用大模型校验并补全字段。"""
        if not self.enabled:
            return {
                "enabled": False,
                "validated": False,
                "message": "AI 校验未启用，返回规则抽取结果",
                "fields": fields,
            }

        if not self.endpoint or not self.api_key:
            return {
                "enabled": True,
                "validated": False,
                "message": "AI 校验配置不完整（缺少 endpoint 或 api_key）",
                "fields": fields,
            }

        user_content = (
            f"## OCR 原始文本\n{raw_text}\n\n"
            f"## 规则提取字段\n{json.dumps(fields, ensure_ascii=False, indent=2)}"
        )

        try:
            result = self._call_chat_completion(user_content)
            return {
                "enabled": True,
                "validated": True,
                "message": "AI 校验完成",
                "fields": result.get("fields", fields),
                "corrections": result.get("corrections", []),
                "confidence": result.get("confidence", 0.0),
            }
        except Exception as exc:
            logger.warning("AI 校验调用失败: %s", exc)
            return {
                "enabled": True,
                "validated": False,
                "message": f"AI 校验调用失败: {exc}",
                "fields": fields,
            }

    def _call_chat_completion(self, user_content: str) -> dict:
        """发起 OpenAI 兼容的 Chat Completion 请求。"""
        url = f"{self.endpoint}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        }

        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()

        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        # 尝试从返回内容中解析 JSON（兼容 markdown 包裹）
        return self._parse_json_response(content)

    @staticmethod
    def _parse_json_response(content: str) -> dict:
        """从模型返回文本中提取 JSON 对象。"""
        content = content.strip()
        # 去掉 markdown 代码块包裹
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # 尝试找第一个 { 到最后一个 }
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end != -1:
                return json.loads(content[start:end + 1])
            raise
