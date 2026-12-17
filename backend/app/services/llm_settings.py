from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.llm_provider_config import LLMProviderConfig

# Providers that expose an OpenAI-compatible Chat Completions API.
# Value = default base URL (None => official OpenAI endpoint).
OPENAI_COMPATIBLE_BASE_URLS: dict[str, str | None] = {
    "openai": None,
    "deepseek": "https://api.deepseek.com",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "ollama": "http://host.docker.internal:11434/v1",
}

DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "deepseek": "deepseek-chat",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "openai/gpt-4o-mini",
    "gemini": "gemini-2.0-flash",
    "ollama": "llama3.2",
}


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    model: str
    api_key: str
    base_url: str | None


def load_current_llm_settings(db: Session) -> LLMSettings | None:
    """Return the provider/model chosen on the Models page, or None if unusable."""
    config = db.scalar(
        select(LLMProviderConfig).where(
            LLMProviderConfig.is_current.is_(True),
            LLMProviderConfig.is_disabled.is_(False),
        )
    )
    if config is None or config.provider not in OPENAI_COMPATIBLE_BASE_URLS:
        return None

    api_key = config.api_key or ("ollama" if config.provider == "ollama" else None)
    if not api_key:
        return None

    return LLMSettings(
        provider=config.provider,
        model=config.model or DEFAULT_MODELS[config.provider],
        api_key=api_key,
        base_url=config.base_url or OPENAI_COMPATIBLE_BASE_URLS[config.provider],
    )
