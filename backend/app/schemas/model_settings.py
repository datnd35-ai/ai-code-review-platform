from pydantic import BaseModel


class ProviderFieldState(BaseModel):
    configured: bool
    last4: str | None = None


class ProviderItemResponse(BaseModel):
    provider: str
    label: str
    provider_group: str
    requires_api_key: bool
    status: str
    disabled: bool
    current: bool
    model: str | None = None
    small_model: str | None = None
    base_url: str | None = None
    key_state: ProviderFieldState


class ModelCatalogItemResponse(BaseModel):
    id: str
    label: str
    tools: bool = False
    reasoning: bool = False
    free: bool = False
    context: int | None = None


class ModelSettingsResponse(BaseModel):
    provider: str | None = None
    model: str | None = None
    small_model: str | None = None
    disabled_providers: list[str]
    pinned_models: list[str]
    default_pinned_model: str | None = None


class ModelsDataResponse(BaseModel):
    settings: ModelSettingsResponse
    providers: list[ProviderItemResponse]


class ProviderUpsertRequest(BaseModel):
    provider: str
    key: str | None = None
    base_url: str | None = None
    model: str | None = None
    small_model: str | None = None
    activate: bool = True
    disabled: bool | None = None


class ProviderUpsertResponse(BaseModel):
    ok: bool
    settings: ModelSettingsResponse
    providers: list[ProviderItemResponse]


class PinActionRequest(BaseModel):
    provider: str
    model: str
    action: str


class PinActionResponse(BaseModel):
    ok: bool
    settings: ModelSettingsResponse
