import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import { ModelProvider, ProviderGroup } from '../../models/models.model';
import { ModelsService } from '../../services/models.service';

interface ProviderFormState {
    key: string;
    baseUrl: string;
    model: string;
    smallModel: string;
}

@Component({
    selector: 'app-models-page',
    standalone: true,
    imports: [FormsModule, LoadingComponent],
    templateUrl: './models-page.component.html',
    styleUrl: './models-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ModelsPageComponent {
    private readonly logoByProvider: Record<string, string> = {
        openai: 'openai.svg',
        anthropic: 'anthropic.svg',
        deepseek: 'deepseek.svg',
        gemini: 'gemini.svg',
        groq: 'groq.svg',
        openrouter: 'openrouter.svg',
        ollama: 'ollama.svg',
    };

    readonly modelsService = inject(ModelsService);

    readonly loading = this.modelsService.loading;
    readonly error = this.modelsService.error;
    readonly providers = this.modelsService.providers;
    readonly catalog = this.modelsService.catalog;

    readonly isModalOpen = signal<boolean>(false);
    readonly selectedProvider = signal<ModelProvider | null>(null);
    readonly pendingProviderAction = signal<string | null>(null);

    formState: ProviderFormState = {
        key: '',
        baseUrl: '',
        model: '',
        smallModel: '',
    };

    constructor() {
        void this.modelsService.loadData();
    }

    providersByGroup(group: ProviderGroup): ModelProvider[] {
        return this.providers().filter((provider) => provider.providerGroup === group);
    }

    async openProviderModal(provider: ModelProvider): Promise<void> {
        this.selectedProvider.set(provider);
        this.formState = {
            key: '',
            baseUrl: provider.baseUrl ?? '',
            model: provider.model ?? '',
            smallModel: provider.smallModel ?? provider.model ?? '',
        };
        this.isModalOpen.set(true);
        await this.modelsService.loadCatalog(provider.provider);
    }

    closeProviderModal(): void {
        this.isModalOpen.set(false);
        this.selectedProvider.set(null);
    }

    async saveProvider(): Promise<void> {
        const selectedProvider = this.selectedProvider();
        if (!selectedProvider) {
            return;
        }

        const formState = this.formState;

        await this.modelsService.upsertProvider({
            provider: selectedProvider.provider,
            key: formState.key || undefined,
            base_url: formState.baseUrl || null,
            model: formState.model || null,
            small_model: formState.smallModel || null,
            activate: false,
        });

        if (!this.error()) {
            this.closeProviderModal();
        }
    }

    providerStatusLabel(provider: ModelProvider): string {
        if (provider.current) {
            return 'current';
        }

        if (provider.status === 'disabled') {
            return 'disabled';
        }

        if (provider.status === 'enabled') {
            return 'enabled';
        }

        if (provider.status === 'configured') {
            return 'configured';
        }

        return 'unconfigured';
    }

    providerLogo(provider: string): string {
        const fileName = this.logoByProvider[provider] ?? 'openrouter.svg';
        return `/assets/provider-logos/${fileName}`;
    }

    providerActionPending(provider: ModelProvider): boolean {
        return this.pendingProviderAction() === provider.provider;
    }

    async setProviderActive(provider: ModelProvider): Promise<void> {
        if (provider.current || provider.disabled) {
            return;
        }

        this.pendingProviderAction.set(provider.provider);
        try {
            await this.modelsService.upsertProvider({
                provider: provider.provider,
                activate: true,
            });
        } finally {
            this.pendingProviderAction.set(null);
        }
    }

    async disableProvider(provider: ModelProvider): Promise<void> {
        if (provider.disabled) {
            return;
        }

        this.pendingProviderAction.set(provider.provider);
        try {
            await this.modelsService.upsertProvider({
                provider: provider.provider,
                disabled: true,
            });
        } finally {
            this.pendingProviderAction.set(null);
        }
    }

    async enableProvider(provider: ModelProvider): Promise<void> {
        if (!provider.disabled) {
            return;
        }

        this.pendingProviderAction.set(provider.provider);
        try {
            await this.modelsService.upsertProvider({
                provider: provider.provider,
                disabled: false,
                activate: false,
            });
        } finally {
            this.pendingProviderAction.set(null);
        }
    }
}
