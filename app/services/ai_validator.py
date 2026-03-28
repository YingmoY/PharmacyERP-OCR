from __future__ import annotations


class AIModelValidatorService:
    """外部 AI 大模型校验服务（占位实现）。"""

    def __init__(self, enabled: bool, endpoint: str, api_key: str) -> None:
        self.enabled = enabled
        self.endpoint = endpoint
        self.api_key = api_key

    def validate_and_enrich(self, raw_text: str, fields: dict[str, str]) -> dict:
        """校验并补全字段。

        当前仅预留框架，后续可在此接入 OpenAI、Azure OpenAI 或企业内网模型。
        """
        if not self.enabled:
            return {
                "enabled": False,
                "validated": False,
                "message": "AI 校验未启用，返回规则抽取结果",
                "fields": fields,
            }

        # TODO: 在这里发起 HTTP 请求调用外部模型接口。
        # 这里先返回占位结构，避免阻塞主流程联调。
        _ = raw_text
        return {
            "enabled": True,
            "validated": False,
            "message": "AI 校验框架已建立，当前版本未实现远程调用",
            "fields": fields,
        }
