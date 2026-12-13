import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

type ArenaModelType = 'private' | 'open_source';
type ArenaSort = 'score_desc' | 'score_asc' | 'cost_asc' | 'cost_desc' | 'model_asc';

interface ArenaEntry {
    model: string;
    type: ArenaModelType;
    vendor: string;
    costInput: number;
    costOutput: number;
    score: number;
}

@Component({
    selector: 'app-model-arena-page',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './model-arena-page.component.html',
    styleUrl: './model-arena-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ModelArenaPageComponent {
    readonly arenaQuery = signal<string>('');
    readonly arenaTypeFilter = signal<'all' | ArenaModelType>('all');
    readonly arenaVendorFilter = signal<string>('all');
    readonly arenaSort = signal<ArenaSort>('score_desc');

    readonly arenaEntries = signal<ArenaEntry[]>([
        {
            model: 'gemini-2.0-flash-001',
            type: 'private',
            vendor: 'Google',
            costInput: 0.15,
            costOutput: 0.6,
            score: 0.938,
        },
        { model: 'gpt-4o-2024-11-20', type: 'private', vendor: 'OpenAI', costInput: 2.5, costOutput: 10, score: 0.9 },
        {
            model: 'gemini-1.5-flash',
            type: 'private',
            vendor: 'Google',
            costInput: 0.07,
            costOutput: 0.3,
            score: 0.895,
        },
        {
            model: 'gemini-1.5-pro',
            type: 'private',
            vendor: 'Google',
            costInput: 1.25,
            costOutput: 5,
            score: 0.885,
        },
        { model: 'o1-2024-12-17', type: 'private', vendor: 'OpenAI', costInput: 15, costOutput: 60, score: 0.876 },
        {
            model: 'o3-mini-2025-01-31',
            type: 'private',
            vendor: 'OpenAI',
            costInput: 1.1,
            costOutput: 4.4,
            score: 0.847,
        },
        {
            model: 'mistral-small-2501',
            type: 'open_source',
            vendor: 'Mistral',
            costInput: 0.9,
            costOutput: 0.9,
            score: 0.832,
        },
        {
            model: 'gpt-4o-mini',
            type: 'private',
            vendor: 'OpenAI',
            costInput: 0.15,
            costOutput: 0.6,
            score: 0.832,
        },
        {
            model: 'qwen2.5-72b-instruct',
            type: 'open_source',
            vendor: 'Alibaba',
            costInput: 0.9,
            costOutput: 0.9,
            score: 0.817,
        },
        { model: 'mistral-large-2411', type: 'private', vendor: 'Mistral', costInput: 2, costOutput: 6, score: 0.81 },
        {
            model: 'claude-3-5-sonnet-20241022',
            type: 'private',
            vendor: 'Anthropic',
            costInput: 3,
            costOutput: 15,
            score: 0.801,
        },
        {
            model: 'Llama-3.3-70B-Instruct-Turbo',
            type: 'open_source',
            vendor: 'Meta',
            costInput: 0.9,
            costOutput: 0.9,
            score: 0.774,
        },
        {
            model: 'claude-3-5-haiku-20241022',
            type: 'private',
            vendor: 'Anthropic',
            costInput: 0.8,
            costOutput: 4,
            score: 0.765,
        },
        { model: 'mistral-small-2409', type: 'private', vendor: 'Mistral', costInput: 0.2, costOutput: 0.6, score: 0.75 },
        {
            model: 'ministral-8b-2410',
            type: 'private',
            vendor: 'Mistral',
            costInput: 0.1,
            costOutput: 0.1,
            score: 0.689,
        },
        {
            model: 'Meta-Llama-3.1-8B-Instruct-Turbo',
            type: 'open_source',
            vendor: 'Meta',
            costInput: 0.2,
            costOutput: 0.2,
            score: 0.678,
        },
        {
            model: 'open-mistral-nemo-2407',
            type: 'open_source',
            vendor: 'Mistral',
            costInput: 0.15,
            costOutput: 0.15,
            score: 0.661,
        },
    ]);

    readonly arenaVendorOptions = computed(() => {
        const options = new Set(this.arenaEntries().map((entry) => entry.vendor));
        return Array.from(options).sort((a, b) => a.localeCompare(b));
    });

    readonly filteredArenaRows = computed(() => {
        const query = this.arenaQuery().trim().toLowerCase();
        const typeFilter = this.arenaTypeFilter();
        const vendorFilter = this.arenaVendorFilter();
        const sort = this.arenaSort();

        const rows = this.arenaEntries().filter((entry) => {
            const matchesQuery =
                query.length === 0 ||
                entry.model.toLowerCase().includes(query) ||
                entry.vendor.toLowerCase().includes(query);
            const matchesType = typeFilter === 'all' || entry.type === typeFilter;
            const matchesVendor = vendorFilter === 'all' || entry.vendor === vendorFilter;

            return matchesQuery && matchesType && matchesVendor;
        });

        const sortedRows = [...rows].sort((a, b) => {
            if (sort === 'score_asc') {
                return a.score - b.score;
            }

            if (sort === 'cost_asc') {
                return this.totalCost(a) - this.totalCost(b);
            }

            if (sort === 'cost_desc') {
                return this.totalCost(b) - this.totalCost(a);
            }

            if (sort === 'model_asc') {
                return a.model.localeCompare(b.model);
            }

            return b.score - a.score;
        });

        return sortedRows.map((entry, index) => ({
            ...entry,
            rank: index + 1,
        }));
    });

    formatArenaCost(entry: ArenaEntry): string {
        return `$${this.trimCost(entry.costInput)}/$${this.trimCost(entry.costOutput)}`;
    }

    arenaTypeLabel(type: ArenaModelType): string {
        return type === 'private' ? 'Private' : 'Open source';
    }

    scorePercent(score: number): number {
        return Math.max(0, Math.min(100, Math.round(score * 100)));
    }

    rankLabel(rank: number): string {
        if (rank === 1) {
            return '1st';
        }

        if (rank === 2) {
            return '2nd';
        }

        if (rank === 3) {
            return '3rd';
        }

        return `${rank}`;
    }

    rankClass(rank: number): string {
        if (rank === 1) {
            return 'gold';
        }

        if (rank === 2) {
            return 'silver';
        }

        if (rank === 3) {
            return 'bronze';
        }

        return 'neutral';
    }

    private totalCost(entry: ArenaEntry): number {
        return entry.costInput + entry.costOutput;
    }

    private trimCost(value: number): string {
        if (Number.isInteger(value)) {
            return value.toFixed(2);
        }

        return value.toString();
    }
}
