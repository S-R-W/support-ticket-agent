"""Select LLM provider from LLM_PROVIDER env var."""

from __future__ import annotations

from support_agent.config import get_settings
from support_agent.llm.base import LLMProvider, MockLLM
from support_agent.llm.bedrock import BedrockLLM
from support_agent.llm.gemini import GeminiLLM


def get_llm() -> LLMProvider:
    settings = get_settings()
    if settings.mock_llm:
        return MockLLM()
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini":
        return GeminiLLM()
    if provider == "bedrock":
        return BedrockLLM()
    if provider == "mock":
        return MockLLM()
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}. Use gemini, bedrock, or mock.")
