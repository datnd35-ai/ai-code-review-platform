export type ProviderStatus = 'unconfigured' | 'configured' | 'enabled' | 'disabled';
export type ProviderGroup = 'model_makers' | 'inference_platforms' | 'on_this_computer';

export interface ProviderFieldState {
    configured: boolean;
    last4: string | null;
}

export interface ModelProvider {
    provider: string;
    label: string;
    providerGroup: ProviderGroup;
    requiresApiKey: boolean;
    status: ProviderStatus;
    disabled: boolean;
    current: boolean;
    model: string | null;
    smallModel: string | null;
    baseUrl: string | null;
    keyState: ProviderFieldState;
}

export interface ModelSettings {
    provider: string | null;
    model: string | null;
    smallModel: string | null;
    disabledProviders: string[];
    pinnedModels: string[];
    defaultPinnedModel: string | null;
}

export interface ModelCatalogItem {
    id: string;
    label: string;
    tools: boolean;
    reasoning: boolean;
    free: boolean;
    context: number | null;
}
