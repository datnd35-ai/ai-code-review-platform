from collections.abc import Mapping

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.llm_pinned_model import LLMPinnedModel
from app.models.llm_provider_config import LLMProviderConfig
from app.schemas.model_settings import (
    ModelCatalogItemResponse,
    ModelsDataResponse,
    ModelSettingsResponse,
    PinActionRequest,
    PinActionResponse,
    ProviderFieldState,
    ProviderItemResponse,
    ProviderUpsertRequest,
    ProviderUpsertResponse,
)

router = APIRouter(prefix="/models", tags=["models"])


PROVIDER_CATALOG: dict[str, dict[str, object]] = {
    "openai": {
        "label": "OpenAI",
        "group": "model_makers",
        "requires_api_key": True,
        "models": [
            {
                "id": "gpt-4.1",
                "label": "GPT-4.1",
                "tools": True,
                "reasoning": True,
                "context": 128000,
            },
            {
                "id": "gpt-4o-mini",
                "label": "GPT-4o mini",
                "tools": True,
                "context": 128000,
            },
        ],
    },
    "anthropic": {
        "label": "Anthropic",
        "group": "model_makers",
        "requires_api_key": True,
        "models": [
            {
                "id": "claude-3-7-sonnet-latest",
                "label": "Claude 3.7 Sonnet",
                "tools": True,
                "reasoning": True,
                "context": 200000,
            },
            {
                "id": "claude-3-5-haiku-latest",
                "label": "Claude 3.5 Haiku",
                "tools": True,
                "context": 200000,
            },
        ],
    },
    "deepseek": {
        "label": "DeepSeek",
        "group": "model_makers",
        "requires_api_key": True,
        "models": [
            {
                "id": "deepseek-chat",
                "label": "DeepSeek Chat",
                "tools": True,
                "context": 128000,
            },
            {
                "id": "deepseek-reasoner",
                "label": "DeepSeek Reasoner",
                "reasoning": True,
                "context": 64000,
            },
        ],
    },
    "gemini": {
        "label": "Gemini",
        "group": "model_makers",
        "requires_api_key": True,
        "models": [
            {
                "id": "gemini-2.0-flash",
                "label": "Gemini 2.0 Flash",
                "tools": True,
                "context": 1000000,
            },
            {
                "id": "gemini-2.5-pro",
                "label": "Gemini 2.5 Pro",
                "reasoning": True,
                "context": 1000000,
            },
        ],
    },
    "groq": {
        "label": "Groq",
        "group": "inference_platforms",
        "requires_api_key": True,
        "models": [
            {
                "id": "llama-3.3-70b-versatile",
                "label": "Llama 3.3 70B",
                "tools": True,
                "context": 128000,
            },
            {
                "id": "mixtral-8x7b-32768",
                "label": "Mixtral 8x7B",
                "free": True,
                "context": 32768,
            },
        ],
    },
    "openrouter": {
        "label": "OpenRouter",
        "group": "inference_platforms",
        "requires_api_key": True,
        "models": [
            {
                "id": "openai/gpt-4o-mini",
                "label": "OpenAI / GPT-4o mini",
                "tools": True,
                "context": 128000,
            },
            {
                "id": "anthropic/claude-3.5-sonnet",
                "label": "Anthropic / Claude 3.5",
                "reasoning": True,
                "context": 200000,
            },
        ],
    },
    "ollama": {
        "label": "On this computer",
        "group": "on_this_computer",
        "requires_api_key": False,
        "models": [
            {
                "id": "llama3.2",
                "label": "llama3.2",
                "free": True,
                "context": 8192,
            },
            {
                "id": "qwen2.5-coder",
                "label": "qwen2.5-coder",
                "free": True,
                "context": 32768,
            },
        ],
    },
}


@router.get("/data", response_model=ModelsDataResponse)
def get_models_data(db: Session = Depends(get_db)) -> ModelsDataResponse:
    settings, providers = _build_settings_and_provider_list(db)
    return ModelsDataResponse(settings=settings, providers=providers)


@router.get("/catalog", response_model=list[ModelCatalogItemResponse])
def list_models(provider: str = Query(...)) -> list[ModelCatalogItemResponse]:
    normalized_provider = provider.strip().lower()
    catalog = PROVIDER_CATALOG.get(normalized_provider)
    if not catalog:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found",
        )

    model_items = catalog.get("models", [])
    return [ModelCatalogItemResponse(**model_item) for model_item in model_items]


@router.post("/providers", response_model=ProviderUpsertResponse)
def upsert_provider(
    payload: ProviderUpsertRequest,
    db: Session = Depends(get_db),
) -> ProviderUpsertResponse:
    provider = payload.provider.strip().lower()
    provider_meta = PROVIDER_CATALOG.get(provider)

    if provider_meta is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported provider",
        )

    config = db.scalar(select(LLMProviderConfig).where(LLMProviderConfig.provider == provider))
    if config is None:
        config = LLMProviderConfig(
            provider=provider,
            display_name=provider_meta["label"],
            provider_group=provider_meta["group"],
        )
        db.add(config)
        db.flush()

    if payload.disabled is not None:
        if payload.disabled and config.is_current:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot disable current provider",
            )
        config.is_disabled = payload.disabled
        db.commit()
        settings, providers = _build_settings_and_provider_list(db)
        return ProviderUpsertResponse(ok=True, settings=settings, providers=providers)

    if payload.key is not None:
        config.api_key = payload.key.strip() or None
    if payload.base_url is not None:
        config.base_url = payload.base_url.strip() or None
    if payload.model is not None:
        config.model = payload.model.strip() or None
    if payload.small_model is not None:
        config.small_model = payload.small_model.strip() or None

    if payload.activate:
        if config.is_disabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provider is disabled",
            )

        if provider_meta["requires_api_key"] and not config.api_key:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provider key is required",
            )

        for item in db.scalars(select(LLMProviderConfig)).all():
            item.is_current = item.provider == provider
    elif config.is_current and not config.model:
        config.model = payload.model or _default_model_for_provider(provider)

    if not config.model:
        config.model = _default_model_for_provider(provider)
    if not config.small_model:
        config.small_model = config.model

    db.commit()
    settings, providers = _build_settings_and_provider_list(db)
    return ProviderUpsertResponse(ok=True, settings=settings, providers=providers)


@router.post("/pin", response_model=PinActionResponse)
def pin_action(
    payload: PinActionRequest,
    db: Session = Depends(get_db),
) -> PinActionResponse:
    provider = payload.provider.strip().lower()
    action = payload.action.strip().lower()
    model = payload.model.strip()

    if provider not in PROVIDER_CATALOG:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported provider",
        )
    if not model:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Model is required",
        )
    if action not in {"pin", "unpin", "default"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid pin action",
        )

    pinned = db.scalar(
        select(LLMPinnedModel).where(
            LLMPinnedModel.provider == provider,
            LLMPinnedModel.model == model,
        )
    )

    if action == "pin":
        if pinned is None:
            db.add(LLMPinnedModel(provider=provider, model=model, is_default=False))
    elif action == "unpin":
        if pinned is not None:
            db.delete(pinned)
    else:
        if pinned is None:
            pinned = LLMPinnedModel(provider=provider, model=model, is_default=True)
            db.add(pinned)
        for item in db.scalars(
            select(LLMPinnedModel).where(LLMPinnedModel.provider == provider)
        ).all():
            item.is_default = item.model == model

    db.commit()
    settings, _ = _build_settings_and_provider_list(db)
    return PinActionResponse(ok=True, settings=settings)


def _build_settings_and_provider_list(
    db: Session,
) -> tuple[ModelSettingsResponse, list[ProviderItemResponse]]:
    configs = {item.provider: item for item in db.scalars(select(LLMProviderConfig)).all()}
    pinned_items = db.scalars(
        select(LLMPinnedModel).order_by(LLMPinnedModel.created_at.asc())
    ).all()

    providers: list[ProviderItemResponse] = []
    current_provider: str | None = None
    current_model: str | None = None
    current_small_model: str | None = None
    disabled_providers: list[str] = []

    for provider_key, provider_meta in PROVIDER_CATALOG.items():
        config = configs.get(provider_key)
        api_key = config.api_key if config else None
        meta = _meta(provider_meta)
        configured = bool(api_key) or (not bool(meta["requires_api_key"]))

        if config and config.is_current:
            current_provider = provider_key
            current_model = config.model
            current_small_model = config.small_model
        if config and config.is_disabled:
            disabled_providers.append(provider_key)

        providers.append(
            ProviderItemResponse(
                provider=provider_key,
                label=str(meta["label"]),
                provider_group=str(meta["group"]),
                requires_api_key=bool(meta["requires_api_key"]),
                status=_derive_provider_status(
                    configured=configured,
                    disabled=bool(config and config.is_disabled),
                ),
                disabled=bool(config and config.is_disabled),
                current=bool(config and config.is_current),
                model=config.model if config else _default_model_for_provider(provider_key),
                small_model=(
                    config.small_model
                    if config
                    else _default_model_for_provider(provider_key)
                ),
                base_url=config.base_url if config else None,
                key_state=ProviderFieldState(
                    configured=configured,
                    last4=api_key[-4:] if api_key else None,
                ),
            )
        )

    pinned_models = [f"{item.provider}:{item.model}" for item in pinned_items]
    default_pin = next(
        (f"{item.provider}:{item.model}" for item in pinned_items if item.is_default),
        None,
    )

    settings = ModelSettingsResponse(
        provider=current_provider,
        model=current_model,
        small_model=current_small_model,
        disabled_providers=disabled_providers,
        pinned_models=pinned_models,
        default_pinned_model=default_pin,
    )

    return settings, providers


def _derive_provider_status(*, configured: bool, disabled: bool) -> str:
    if not configured:
        return "unconfigured"
    if disabled:
        return "configured"
    return "enabled"


def _default_model_for_provider(provider: str) -> str:
    catalog = PROVIDER_CATALOG.get(provider, {})
    models = catalog.get("models", [])
    if not models:
        return ""
    return str(models[0]["id"])


def _meta(provider_meta: Mapping[str, object]) -> Mapping[str, object]:
    return provider_meta
