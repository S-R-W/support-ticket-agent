"""Amazon Bedrock Claude provider for AWS deploys."""

from __future__ import annotations

import json
from typing import Any

from support_agent.config import get_settings
from support_agent.llm.base import LLMProvider
from support_agent.observability import Usage, estimate_tokens


class BedrockLLM(LLMProvider):
    name = "bedrock"

    def __init__(self, model_id: str | None = None, region: str | None = None) -> None:
        settings = get_settings()
        self.model = model_id or settings.bedrock_model_id
        self.region = region or settings.aws_region

    def complete(self, system: str, user: str) -> tuple[str, Usage]:
        import boto3

        client = boto3.client("bedrock-runtime", region_name=self.region)
        body: dict[str, Any] = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1200,
            "temperature": 0.2,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        response = client.invoke_model(
            modelId=self.model,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        payload = json.loads(response["body"].read())
        text_parts = []
        for block in payload.get("content", []):
            if block.get("type") == "text":
                text_parts.append(block.get("text", ""))
        text = "\n".join(text_parts).strip()
        usage_meta = payload.get("usage") or {}
        usage = Usage(
            prompt_tokens=int(usage_meta.get("input_tokens") or estimate_tokens(system + user)),
            completion_tokens=int(
                usage_meta.get("output_tokens") or estimate_tokens(text)
            ),
            model=self.model,
        )
        return text, usage
