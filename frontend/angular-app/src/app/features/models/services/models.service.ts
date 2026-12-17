import { Injectable, signal } from '@angular/core';

import { ModelCatalogItem, ModelProvider, ModelSettings } from '../models/models.model';

interface ProviderFieldStateApi {
    configured: boolean;
    last4: string | null;
}

interface ProviderApiItem {
    provider: string;
    label: string;
    provider_group: string;
    requires_api_key: boolean;
    status: string;
    disabled: boolean;
    current: boolean;
    model: string | null;
    small_model: string | null;
    base_url: string | null;
    key_state: ProviderFieldStateApi;
}

interface SettingsApiItem {
    provider: string | null;
    model: string | null;
    small_model: string | null;
    disabled_providers: string[];
    pinned_models: string[];
    default_pinned_model: string | null;
}

interface ModelsDataApiResponse {
    settings: SettingsApiItem;
    providers: ProviderApiItem[];
}

interface ProviderUpsertApiResponse {
    ok: boolean;
    settings: SettingsApiItem;
    providers: ProviderApiItem[];
}

interface PinActionApiResponse {
    ok: boolean;
    settings: SettingsApiItem;
}

interface ModelCatalogApiItem {
    id: string;
    label: string;
    tools: boolean;
    reasoning: boolean;
    free: boolean;
    context: number | null;
}

interface ProviderUpsertPayload {
    provider: string;
    key?: string | null;
    base_url?: string | null;
    model?: string | null;
    small_model?: string | null;
    activate?: boolean;
    disabled?: boolean;
}

@Injectable({
    providedIn: 'root',
})
export class ModelsService {
    readonly loading = signal<boolean>(false);
    readonly catalogLoading = signal<boolean>(false);
    readonly error = signal<string | null>(null);

    readonly settings = signal<ModelSettings>({
        provider: null,
        model: null,
        smallModel: null,
        disabledProviders: [],
        pinnedModels: [],
        defaultPinnedModel: null,
    });
    readonly providers = signal<ModelProvider[]>([]);
    readonly catalog = signal<ModelCatalogItem[]>([]);

    async loadData(): Promise<void> {
        this.loading.set(true);
        this.error.set(null);
        try {
            const response = await this.fetchModelsData();
            this.settings.set(this.mapSettings(response.settings));
            this.providers.set(response.providers.map((item) => this.mapProvider(item)));
        } catch {
            this.error.set('Failed to load model settings from backend.');
        } finally {
            this.loading.set(false);
        }
    }

    async loadCatalog(provider: string): Promise<void> {
        this.catalogLoading.set(true);
        this.error.set(null);

        try {
            const response = await this.fetchCatalog(provider);
            this.catalog.set(response.map((item) => this.mapCatalogItem(item)));
        } catch {
            this.error.set('Failed to load model catalog for selected provider.');
            this.catalog.set([]);
        } finally {
            this.catalogLoading.set(false);
        }
    }

    async upsertProvider(payload: ProviderUpsertPayload): Promise<void> {
        this.error.set(null);
        try {
            const response = await this.postProvider(payload);
            this.settings.set(this.mapSettings(response.settings));
            this.providers.set(response.providers.map((item) => this.mapProvider(item)));
        } catch (error) {
            this.error.set(error instanceof Error ? error.message : 'Failed to save provider settings.');
        }
    }

    async pinModel(provider: string, model: string, action: 'pin' | 'unpin' | 'default'): Promise<void> {
        this.error.set(null);
        try {
            const response = await this.postPinAction(provider, model, action);
            this.settings.set(this.mapSettings(response.settings));
        } catch {
            this.error.set('Failed to update pinned model list.');
        }
    }

    isPinned(provider: string, model: string): boolean {
        return this.settings().pinnedModels.includes(`${provider}:${model}`);
    }

    isDefaultPinned(provider: string, model: string): boolean {
        return this.settings().defaultPinnedModel === `${provider}:${model}`;
    }

    private async fetchModelsData(): Promise<ModelsDataApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/models/data');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load model data: ${response.status}`);
        }

        return (await response.json()) as ModelsDataApiResponse;
    }

    private async fetchCatalog(provider: string): Promise<ModelCatalogApiItem[]> {
        const backendApiUrl = this.resolveBackendApiUrl(
            `/api/v1/models/catalog?provider=${encodeURIComponent(provider)}`,
        );
        const response = await fetch(backendApiUrl);
        if (!response.ok) {
            throw new Error(`Failed to load model catalog: ${response.status}`);
        }

        return (await response.json()) as ModelCatalogApiItem[];
    }

    private async postProvider(payload: ProviderUpsertPayload): Promise<ProviderUpsertApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/models/providers');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            const detail = await this.readErrorDetail(response);
            throw new Error(detail || `Failed to save provider settings: ${response.status}`);
        }

        return (await response.json()) as ProviderUpsertApiResponse;
    }

    private async postPinAction(
        provider: string,
        model: string,
        action: 'pin' | 'unpin' | 'default',
    ): Promise<PinActionApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/models/pin');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ provider, model, action }),
        });

        if (!response.ok) {
            throw new Error(`Failed to update pin settings: ${response.status}`);
        }

        return (await response.json()) as PinActionApiResponse;
    }

    private mapProvider(item: ProviderApiItem): ModelProvider {
        const normalizedStatus = item.status.toLowerCase();
        const status =
            normalizedStatus === 'enabled' ||
                normalizedStatus === 'configured' ||
                normalizedStatus === 'disabled'
                ? normalizedStatus
                : 'unconfigured';

        return {
            provider: item.provider,
            label: item.label,
            providerGroup: this.mapProviderGroup(item.provider_group),
            requiresApiKey: item.requires_api_key,
            status,
            disabled: item.disabled,
            current: item.current,
            model: item.model,
            smallModel: item.small_model,
            baseUrl: item.base_url,
            keyState: {
                configured: item.key_state.configured,
                last4: item.key_state.last4,
            },
        };
    }

    private mapSettings(item: SettingsApiItem): ModelSettings {
        return {
            provider: item.provider,
            model: item.model,
            smallModel: item.small_model,
            disabledProviders: item.disabled_providers,
            pinnedModels: item.pinned_models,
            defaultPinnedModel: item.default_pinned_model,
        };
    }

    private mapCatalogItem(item: ModelCatalogApiItem): ModelCatalogItem {
        return {
            id: item.id,
            label: item.label,
            tools: item.tools,
            reasoning: item.reasoning,
            free: item.free,
            context: item.context,
        };
    }

    private mapProviderGroup(group: string): 'model_makers' | 'inference_platforms' | 'on_this_computer' {
        if (group === 'inference_platforms') {
            return 'inference_platforms';
        }

        if (group === 'on_this_computer') {
            return 'on_this_computer';
        }

        return 'model_makers';
    }

    private resolveBackendApiUrl(path: string): string {
        const normalizedPath = path.startsWith('/') ? path : `/${path}`;

        if (typeof window !== 'undefined' && window.location.port === '4200') {
            const protocol = window.location.protocol;
            const hostname = window.location.hostname;
            return `${protocol}//${hostname}:8000${normalizedPath}`;
        }

        return normalizedPath;
    }

    private async readErrorDetail(response: Response): Promise<string | null> {
        try {
            const payload = (await response.json()) as { detail?: string };
            return payload.detail?.trim() || null;
        } catch {
            return null;
        }
    }
}
