import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import { PullRequestItem } from '../../models/pull-request.model';
import { PullRequestDataService } from '../../services/pull-request-data.service';

@Component({
    selector: 'app-pull-requests-page',
    standalone: true,
    imports: [FormsModule, LoadingComponent],
    templateUrl: './pull-requests-page.component.html',
    styleUrl: './pull-requests-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PullRequestsPageComponent implements OnInit {
    private readonly pullRequestDataService = inject(PullRequestDataService);

    readonly pullRequests = this.pullRequestDataService.pullRequests;

    readonly query = signal<string>('');
    readonly lastSyncedAt = signal<Date>(new Date());
    readonly expandedIds = signal<string[]>([]);
    readonly syncInProgress = signal<boolean>(false);

    readonly loading = this.pullRequestDataService.loading;
    readonly error = this.pullRequestDataService.error;
    readonly syncing = computed<boolean>(() => this.syncInProgress() || this.loading());

    readonly statusFilter = signal<'ALL' | PullRequestItem['state']>('OPEN');
    readonly authorFilter = signal<string>('ALL');
    readonly sortBy = signal<'NEWEST' | 'OLDEST' | 'MOST_FAILED' | 'MOST_TOTAL'>('NEWEST');

    readonly filteredPullRequests = computed<PullRequestItem[]>(() => {
        const query = this.query().trim().toLowerCase();
        const statusFilter = this.statusFilter();
        const authorFilter = this.authorFilter();
        const sortBy = this.sortBy();

        const filtered = this.pullRequests().filter((item: PullRequestItem) => {
            const matchQuery =
                query.length === 0 ||
                item.title.toLowerCase().includes(query) ||
                item.repository.toLowerCase().includes(query) ||
                item.latestRunTitle.toLowerCase().includes(query) ||
                item.latestCommit.toLowerCase().includes(query) ||
                `#${item.number}`.includes(query);

            const matchStatus = statusFilter === 'ALL' || item.state === statusFilter;
            const matchAuthor = authorFilter === 'ALL' || item.author === authorFilter;

            return matchQuery && matchStatus && matchAuthor;
        });

        return filtered.slice().sort((a: PullRequestItem, b: PullRequestItem) => {
            switch (sortBy) {
                case 'OLDEST':
                    return new Date(a.updatedAt).getTime() - new Date(b.updatedAt).getTime();
                case 'MOST_FAILED':
                    return b.resultFailed - a.resultFailed;
                case 'MOST_TOTAL':
                    return this.getTotalTests(b) - this.getTotalTests(a);
                case 'NEWEST':
                default:
                    return new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime();
            }
        });
    });

    readonly authors = computed<string[]>(() => this.pullRequestDataService.getAuthors());

    readonly activeFilterChips = computed<Array<{ key: 'status' | 'author'; label: string }>>(() => {
        const chips: Array<{ key: 'status' | 'author'; label: string }> = [];

        if (this.statusFilter() !== 'ALL') {
            chips.push({ key: 'status', label: `Status: ${this.statusFilter()}` });
        }

        if (this.authorFilter() !== 'ALL') {
            chips.push({ key: 'author', label: `Author: ${this.authorFilter()}` });
        }

        return chips;
    });

    readonly summaryText = computed<string>(() => {
        const count = this.filteredPullRequests().length;
        const total = this.pullRequests().length;
        return `Showing ${count} of ${total} pull requests`;
    });

    readonly lastUpdatedLabel = computed<string>(() => this.getRelativeTime(this.lastSyncedAt()));

    async ngOnInit(): Promise<void> {
        await this.syncData();
    }

    async syncData(): Promise<void> {
        if (this.syncInProgress()) {
            return;
        }

        this.syncInProgress.set(true);
        try {
            await this.pullRequestDataService.syncFromBackend();
            await this.pullRequestDataService.loadFromBackend();
            this.lastSyncedAt.set(new Date());
        } finally {
            this.syncInProgress.set(false);
        }
    }

    isExpanded(id: string): boolean {
        return this.expandedIds().includes(id);
    }

    toggleExpanded(id: string): void {
        const expandedIds = this.expandedIds();

        if (expandedIds.includes(id)) {
            this.expandedIds.set(expandedIds.filter((item: string) => item !== id));
            return;
        }

        this.expandedIds.set([...expandedIds, id]);
    }

    clearAllFilters(): void {
        this.statusFilter.set('ALL');
        this.authorFilter.set('ALL');
    }

    clearChip(key: 'status' | 'author'): void {
        if (key === 'status') {
            this.statusFilter.set('ALL');
            return;
        }

        this.authorFilter.set('ALL');
    }

    formatDuration(seconds: number): string {
        if (seconds < 60) {
            return `${seconds}s`;
        }

        const minutes = Math.floor(seconds / 60);
        const remainder = seconds % 60;
        return `${minutes}m ${remainder}s`;
    }

    getTotalTests(item: PullRequestItem): number {
        return item.resultPassed + item.resultFailed + item.resultWarnings + item.resultSkipped;
    }

    private getRelativeTime(date: Date): string {
        const diffMs = Date.now() - date.getTime();
        const diffSec = Math.max(0, Math.floor(diffMs / 1000));

        if (diffSec < 5) {
            return 'just now';
        }

        if (diffSec < 60) {
            return `${diffSec}s ago`;
        }

        const diffMin = Math.floor(diffSec / 60);
        if (diffMin < 60) {
            return `${diffMin}m ago`;
        }

        const diffHour = Math.floor(diffMin / 60);
        if (diffHour < 24) {
            return `${diffHour}h ago`;
        }

        const diffDay = Math.floor(diffHour / 24);
        return `${diffDay}d ago`;
    }
}
