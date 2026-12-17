from __future__ import annotations

import os
from types import SimpleNamespace

from agent_engine.llm.openai_provider import OpenAIProvider, _ensure_langfuse_host_env


class _FakeOpenAI:
    def __init__(self, *, api_key: str, timeout: float) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **_: object) -> SimpleNamespace:
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"findings": []}'))],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        )


def _module_with_openai() -> SimpleNamespace:
    return SimpleNamespace(OpenAI=_FakeOpenAI)


class _FakeTimeoutOpenAI:
    calls = 0

    def __init__(self, *, api_key: str, timeout: float) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **_: object) -> SimpleNamespace:
        _FakeTimeoutOpenAI.calls += 1
        raise TimeoutError("Request timed out")


def _module_with_timeout_openai() -> SimpleNamespace:
    return SimpleNamespace(OpenAI=_FakeTimeoutOpenAI)


def test_openai_provider_uses_langfuse_openai_when_keys_present(monkeypatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "cmxlkkd3002vfad0jlh08cqas")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")

    def fake_import(name: str) -> SimpleNamespace:
        if name == "langfuse.openai":
            return _module_with_openai()
        raise ImportError(name)

    monkeypatch.setattr("agent_engine.llm.openai_provider.importlib.import_module", fake_import)

    provider = OpenAIProvider(api_key="openai-key")

    assert provider.langfuse_enabled is True
    assert provider._openai_backend == "langfuse.openai"

    response = provider.generate_structured(system_prompt="s", user_prompt="u")
    assert response.payload == {"findings": []}


def test_openai_provider_falls_back_to_openai_when_langfuse_wrapper_not_installed(monkeypatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "cmxlkkd3002vfad0jlh08cqas")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")

    def fake_import(name: str) -> SimpleNamespace:
        if name == "langfuse.openai":
            raise ImportError(name)
        if name == "openai":
            return _module_with_openai()
        raise ImportError(name)

    monkeypatch.setattr("agent_engine.llm.openai_provider.importlib.import_module", fake_import)

    provider = OpenAIProvider(api_key="openai-key")

    assert provider.langfuse_enabled is False
    assert provider._openai_backend == "openai"


def test_langfuse_base_url_is_mapped_to_host(monkeypatch) -> None:
    monkeypatch.delenv("LANGFUSE_HOST", raising=False)
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://jp.cloud.langfuse.com")

    _ensure_langfuse_host_env()

    assert os.environ.get("LANGFUSE_HOST") == "https://jp.cloud.langfuse.com"


def test_langfuse_host_takes_precedence_over_base_url(monkeypatch) -> None:
    monkeypatch.setenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://jp.cloud.langfuse.com")

    _ensure_langfuse_host_env()

    assert os.environ.get("LANGFUSE_HOST") == "https://cloud.langfuse.com"


def test_openai_provider_raises_for_invalid_langfuse_public_key(monkeypatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "not-a-langfuse-key")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")

    try:
        OpenAIProvider(api_key="openai-key")
        assert False, "Expected OpenAIProvider to reject invalid LANGFUSE_PUBLIC_KEY format"
    except RuntimeError as exc:
        assert "LANGFUSE_PUBLIC_KEY looks invalid" in str(exc)


def test_openai_provider_raises_when_only_one_langfuse_key_is_set(monkeypatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "cmxlkkd3002vfad0jlh08cqas")
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    try:
        OpenAIProvider(api_key="openai-key")
        assert False, "Expected OpenAIProvider to require both Langfuse keys"
    except RuntimeError as exc:
        assert "must be configured together" in str(exc)


def test_timeout_error_is_not_retried_by_default(monkeypatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    _FakeTimeoutOpenAI.calls = 0

    def fake_import(name: str) -> SimpleNamespace:
        if name == "openai":
            return _module_with_timeout_openai()
        raise ImportError(name)

    monkeypatch.setattr("agent_engine.llm.openai_provider.importlib.import_module", fake_import)

    provider = OpenAIProvider(api_key="openai-key", timeout_seconds=0.1, max_retries=2)

    try:
        provider.generate_structured(system_prompt="s", user_prompt="u")
        assert False, "Expected timeout failure"
    except RuntimeError as exc:
        assert "timed out" in str(exc).lower()

    assert _FakeTimeoutOpenAI.calls == 1


def test_timeout_error_is_retried_when_enabled(monkeypatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    _FakeTimeoutOpenAI.calls = 0

    def fake_import(name: str) -> SimpleNamespace:
        if name == "openai":
            return _module_with_timeout_openai()
        raise ImportError(name)

    monkeypatch.setattr("agent_engine.llm.openai_provider.importlib.import_module", fake_import)

    provider = OpenAIProvider(
        api_key="openai-key",
        timeout_seconds=0.1,
        max_retries=2,
        retry_on_timeout=True,
    )

    try:
        provider.generate_structured(system_prompt="s", user_prompt="u")
        assert False, "Expected timeout failure"
    except RuntimeError as exc:
        assert "timed out" in str(exc).lower()

    assert _FakeTimeoutOpenAI.calls == 3
