from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(slots=True)
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass(slots=True)
class LLMResponse:
    payload: dict[str, Any]
    model: str
    latency_ms: int
    usage: LLMUsage


class LLMProvider(Protocol):
    """Protocol for providers that can return structured JSON payloads."""

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> LLMResponse: ...


__all__ = ["LLMProvider", "LLMResponse", "LLMUsage"]
