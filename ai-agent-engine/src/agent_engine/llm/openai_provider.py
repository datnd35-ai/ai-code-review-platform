from __future__ import annotations

import json
import importlib
import os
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
        retry_on_timeout: bool = False,
        base_url: str | None = None,
    ) -> None:
        _ensure_langfuse_host_env()
        _validate_langfuse_credentials_if_present()
        OpenAI, backend_name = _resolve_openai_client(enable_langfuse=_langfuse_env_available())

        client_kwargs: dict[str, object] = {"api_key": api_key, "timeout": timeout_seconds}
        if base_url:
            client_kwargs["base_url"] = base_url

        self._client = OpenAI(**client_kwargs)
        self._openai_backend = backend_name
        self.langfuse_enabled = backend_name == "langfuse.openai"
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.retry_on_timeout = retry_on_timeout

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
                if _is_timeout_error(exc) and not self.retry_on_timeout:
                    break
                if not _is_retryable_error(exc):
                    break
                time.sleep(min(0.5 * (2**attempt), 2.0))

        raise RuntimeError(f"OpenAI request failed after retries: {last_error}") from last_error


def _langfuse_env_available() -> bool:
    return bool(_normalized_env("LANGFUSE_PUBLIC_KEY") and _normalized_env("LANGFUSE_SECRET_KEY"))


def _ensure_langfuse_host_env() -> None:
    """Backward-compatible alias for Langfuse endpoint env var.

    Langfuse SDK reads LANGFUSE_HOST. Some project docs and env files historically
    used LANGFUSE_BASE_URL, so we map it automatically when HOST is not provided.
    """

    host = _normalized_env("LANGFUSE_HOST")
    if host:
        os.environ["LANGFUSE_HOST"] = host
        return

    base_url = _normalized_env("LANGFUSE_BASE_URL")
    if base_url:
        os.environ["LANGFUSE_HOST"] = base_url


def _validate_langfuse_credentials_if_present() -> None:
    public_key = _normalized_env("LANGFUSE_PUBLIC_KEY")
    secret_key = _normalized_env("LANGFUSE_SECRET_KEY")

    if not public_key and not secret_key:
        return

    if not public_key or not secret_key:
        raise RuntimeError(
            "Both LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY must be configured together.",
        )

    # Langfuse key formats can vary by generation flow/version.
    # Accept both legacy/public-key prefixes and project-scoped IDs shown in
    # the Langfuse UI onboarding flow.
    if not (
        public_key.startswith("pk-lf-")
        or public_key.startswith("pk-")
        or public_key.startswith("cm")
    ):
        raise RuntimeError(
            "LANGFUSE_PUBLIC_KEY looks invalid. Expected a value from Langfuse API keys "
            "(commonly starting with 'pk-lf-' or 'cm').",
        )

    if not secret_key.startswith("sk-lf-"):
        raise RuntimeError("LANGFUSE_SECRET_KEY is invalid. It must start with 'sk-lf-'.")

    os.environ["LANGFUSE_PUBLIC_KEY"] = public_key
    os.environ["LANGFUSE_SECRET_KEY"] = secret_key


def _normalized_env(name: str) -> str:
    value = os.getenv(name)
    if value is None:
        return ""
    return value.strip().strip('"').strip("'")


def _resolve_openai_client(*, enable_langfuse: bool) -> tuple[type, str]:
    module_candidates = ["langfuse.openai", "openai"] if enable_langfuse else ["openai"]
    last_error: Exception | None = None

    for module_name in module_candidates:
        try:
            module = importlib.import_module(module_name)
        except ImportError as exc:
            last_error = exc
            continue

        openai_cls = getattr(module, "OpenAI", None)
        if openai_cls is None:
            openai_submodule = getattr(module, "openai", None)
            openai_cls = getattr(openai_submodule, "OpenAI", None)

        if openai_cls is not None:
            return openai_cls, module_name

    if last_error is None:
        raise RuntimeError("openai package is required for OpenAIProvider")

    raise RuntimeError("openai package is required for OpenAIProvider") from last_error


def _is_timeout_error(exc: Exception) -> bool:
    name = exc.__class__.__name__.lower()
    message = str(exc).lower()
    return "timeout" in name or "timed out" in message or "timeout" in message


def _is_retryable_error(exc: Exception) -> bool:
    """Best-effort retry classification without hard-coupling to openai exception classes."""

    name = exc.__class__.__name__.lower()
    message = str(exc).lower()

    retryable_name_tokens = (
        "timeout",
        "ratelimit",
        "apierror",
        "apiconnection",
        "serviceunavailable",
        "internalserver",
    )
    if any(token in name for token in retryable_name_tokens):
        return True

    retryable_message_tokens = (
        "rate limit",
        "too many requests",
        "temporarily unavailable",
        "connection reset",
        "connection aborted",
        "internal server error",
        "bad gateway",
        "service unavailable",
        "gateway timeout",
        "timed out",
    )
    return any(token in message for token in retryable_message_tokens)


__all__ = ["OpenAIProvider"]
