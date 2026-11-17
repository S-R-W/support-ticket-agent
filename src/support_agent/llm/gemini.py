"""Google Gemini provider (free-tier friendly for local dev)."""

from __future__ import annotations

import json
from typing import Any

import httpx

from support_agent.config import get_settings
from support_agent.llm.base import LLMProvider
from support_agent.observability import Usage, estimate_tokens


class GeminiLLM(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")

    def complete(self, system: str, user: str) -> tuple[str, Usage]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()

        text = ""
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Unexpected Gemini response: {json.dumps(data)[:400]}") from exc

        usage_meta = data.get("usageMetadata") or {}
        usage = Usage(
            prompt_tokens=int(usage_meta.get("promptTokenCount") or estimate_tokens(system + user)),
            completion_tokens=int(
                usage_meta.get("candidatesTokenCount") or estimate_tokens(text)
            ),
            model=self.model,
        )
        return text, usage
