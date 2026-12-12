import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { PullRequestDataService } from '../../../pull-requests/services/pull-request-data.service';

interface ReviewRun {
    id: string;
    pullRequestNumber: number;
    repository: string;
    title: string;
    author: string;
    durationSec: number;
    status: 'PASSED' | 'FAILED' | 'WARNING';
    updatedAt: string;
}

@Component({
    selector: 'app-review-history-page',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './review-history-page.component.html',
    styleUrl: './review-history-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReviewHistoryPageComponent {
    private readonly pullRequestDataService = inject(PullRequestDataService);

    constructor() {
        if (this.pullRequestDataService.pullRequests().length === 0) {
            void this.pullRequestDataService.loadFromBackend();
        }
    }

    readonly query = signal<string>('');
    readonly statusFilter = signal<'ALL' | ReviewRun['status']>('ALL');
    readonly repositoryFilter = signal<string>('ALL');

    readonly runs = computed<ReviewRun[]>(() =>
        this.pullRequestDataService
            .pullRequests()
            .map((item) => ({
                id: item.id,
                pullRequestNumber: item.number,
                repository: item.repository,
                title: item.latestRunTitle,
                author: item.author,
                durationSec: item.latestDurationSec,
                status: this.resolveStatus(item.resultFailed, item.resultWarnings),
                updatedAt: item.updatedAt,
            }))
            .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()),
    );

    readonly repositories = computed(() => [...new Set(this.runs().map((run) => run.repository))].sort());

    readonly filteredRuns = computed(() => {
        const query = this.query().trim().toLowerCase();
        const statusFilter = this.statusFilter();
        const repositoryFilter = this.repositoryFilter();

        return this.runs().filter((run) => {
            const matchesQuery =
                query.length === 0 ||
                run.title.toLowerCase().includes(query) ||
                run.repository.toLowerCase().includes(query) ||
                run.author.toLowerCase().includes(query) ||
                `#${run.pullRequestNumber}`.includes(query);

            const matchesStatus = statusFilter === 'ALL' || run.status === statusFilter;
            const matchesRepository = repositoryFilter === 'ALL' || run.repository === repositoryFilter;

            return matchesQuery && matchesStatus && matchesRepository;
        });
    });

    formatDuration(seconds: number): string {
        if (seconds < 60) {
            return `${seconds}s`;
        }

        const minutes = Math.floor(seconds / 60);
        const remainder = seconds % 60;
        return `${minutes}m ${remainder}s`;
    }

    formatDate(value: string): string {
        return new Date(value).toLocaleString();
    }

    clearFilters(): void {
        this.query.set('');
        this.statusFilter.set('ALL');
        this.repositoryFilter.set('ALL');
    }

    private resolveStatus(failed: number, warnings: number): ReviewRun['status'] {
        if (failed > 0) {
            return 'FAILED';
        }

        if (warnings > 0) {
            return 'WARNING';
        }

        return 'PASSED';
    }
}
