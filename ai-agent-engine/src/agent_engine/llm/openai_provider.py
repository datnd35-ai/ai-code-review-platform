from __future__ import annotations

import json
import importlib
import time

from agent_engine.llm.provider import LLMResponse, LLMUsage


class OpenAIProvider:
    """OpenAI structured-output provider with timeout, retry and usage metadata."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        try:
            openai_module = importlib.import_module("openai")
            OpenAI = getattr(openai_module, "OpenAI")
        except (ImportError, AttributeError) as exc:
            raise RuntimeError("openai package is required for OpenAIProvider") from exc

        self._client = OpenAI(api_key=api_key, timeout=timeout_seconds)
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> LLMResponse:
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            start = time.perf_counter()
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                latency_ms = int((time.perf_counter() - start) * 1000)

                content = response.choices[0].message.content or "{}"
                payload = json.loads(content)
                usage = response.usage
                usage_data = LLMUsage(
                    prompt_tokens=(usage.prompt_tokens if usage else 0),
                    completion_tokens=(usage.completion_tokens if usage else 0),
                    total_tokens=(usage.total_tokens if usage else 0),
                )

                return LLMResponse(
                    payload=payload,
                    model=self.model,
                    latency_ms=latency_ms,
                    usage=usage_data,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(min(0.5 * (2**attempt), 2.0))

        raise RuntimeError(f"OpenAI request failed after retries: {last_error}") from last_error


__all__ = ["OpenAIProvider"]
