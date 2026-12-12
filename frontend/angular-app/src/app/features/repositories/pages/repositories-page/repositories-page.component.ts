import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import {
    ConnectableRepository,
    Repository,
    RepositoryStatus,
    RepositoryVisibility,
} from '../../models/repository.model';
import { RepositoryService } from '../../services/repository.service';
import { RepositoryConfirmDialogComponent } from '../../components/repository-confirm-dialog/repository-confirm-dialog.component';
import { RepositoryConnectDialogComponent } from '../../components/repository-connect-dialog/repository-connect-dialog.component';
import { RepositoryEmptyStateComponent } from '../../components/repository-empty-state/repository-empty-state.component';
import { RepositoryStatsComponent } from '../../components/repository-stats/repository-stats.component';
import {
    RepositoryToolbarComponent,
    SortOption,
    StatusFilter,
    VisibilityFilter,
} from '../../components/repository-toolbar/repository-toolbar.component';
import { RepositoryTableComponent } from '../../components/repository-table/repository-table.component';

@Component({
    selector: 'app-repositories-page',
    standalone: true,
    imports: [
        RepositoryStatsComponent,
        RepositoryToolbarComponent,
        RepositoryTableComponent,
        RepositoryEmptyStateComponent,
        RepositoryConnectDialogComponent,
        RepositoryConfirmDialogComponent,
        LoadingComponent,
    ],
    templateUrl: './repositories-page.component.html',
    styleUrl: './repositories-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoriesPageComponent {
    private readonly repositoryService = inject(RepositoryService);
    private readonly router = inject(Router);

    readonly loading = this.repositoryService.loading;
    readonly error = this.repositoryService.error;
    readonly stats = this.repositoryService.stats;
    readonly allRepositories = this.repositoryService.repositories;
    readonly connectableRepositories = this.repositoryService.connectableRepositories;
    readonly githubAccounts = this.repositoryService.githubAccounts;

    readonly searchQuery = signal<string>('');
    readonly visibility = signal<VisibilityFilter>('ALL');
    readonly status = signal<StatusFilter>('ALL');
    readonly sortBy = signal<SortOption>('RECENTLY_ADDED');

    readonly page = signal<number>(1);
    readonly pageSize = 5;

    readonly isConnectDialogOpen = signal<boolean>(false);
    readonly repositoryToDisconnect = signal<Repository | null>(null);

    readonly filteredRepositories = computed<Repository[]>(() => {
        const searchQuery = this.searchQuery().trim().toLowerCase();
        const visibility = this.visibility();
        const status = this.status();
        const sortBy = this.sortBy();

        let repositories = this.allRepositories();

        repositories = this.repositoryService.filterByVisibility(
            repositories,
            visibility as RepositoryVisibility | 'ALL',
        );
        repositories = this.repositoryService.filterByStatus(repositories, status as RepositoryStatus | 'ALL');

        if (searchQuery) {
            repositories = repositories.filter(
                (repository) =>
                    repository.name.toLowerCase().includes(searchQuery) ||
                    repository.description.toLowerCase().includes(searchQuery) ||
                    repository.fullName.toLowerCase().includes(searchQuery),
            );
        }

        const sorted = [...repositories];

        switch (sortBy) {
            case 'NAME_ASC':
                sorted.sort((a, b) => a.name.localeCompare(b.name));
                break;
            case 'RECENTLY_UPDATED':
                sorted.sort((a, b) => {
                    const timeA = a.lastReviewAt ? new Date(a.lastReviewAt).getTime() : 0;
                    const timeB = b.lastReviewAt ? new Date(b.lastReviewAt).getTime() : 0;
                    return timeB - timeA;
                });
                break;
            case 'RECENTLY_ADDED':
            default:
                sorted.sort((a, b) => new Date(b.connectedAt).getTime() - new Date(a.connectedAt).getTime());
                break;
        }

        return sorted;
    });

    readonly paginatedRepositories = computed<Repository[]>(() => {
        const offset = (this.page() - 1) * this.pageSize;
        return this.filteredRepositories().slice(offset, offset + this.pageSize);
    });

    constructor() {
        void this.repositoryService.loadMockData();
    }

    onSearchQueryChange(value: string): void {
        this.searchQuery.set(value);
        this.page.set(1);
    }

    onVisibilityChange(value: VisibilityFilter): void {
        this.visibility.set(value);
        this.page.set(1);
    }

    onStatusChange(value: StatusFilter): void {
        this.status.set(value);
        this.page.set(1);
    }

    onSortByChange(value: SortOption): void {
        this.sortBy.set(value);
        this.page.set(1);
    }

    onPageChange(nextPage: number): void {
        this.page.set(nextPage);
    }

    async openConnectDialog(): Promise<void> {
        await this.repositoryService.loadConnectableData();
        this.isConnectDialogOpen.set(true);
    }

    closeConnectDialog(): void {
        this.isConnectDialogOpen.set(false);
    }

    async connectRepositories(selected: ConnectableRepository[]): Promise<void> {
        await this.repositoryService.connectRepositories(selected);
        this.isConnectDialogOpen.set(false);
        this.page.set(1);
    }

    viewDetails(repositoryId: string): void {
        this.router.navigate(['/repositories', repositoryId]);
    }

    async openSettings(repositoryId: string): Promise<void> {
        const repository = this.repositoryService.getRepositoryById(repositoryId);
        if (!repository) {
            return;
        }

        const toggledStatus: RepositoryStatus = repository.status === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE';
        await this.repositoryService.setRepositoryStatus(repositoryId, toggledStatus);
    }

    requestDisconnect(repositoryId: string): void {
        const repository = this.repositoryService.getRepositoryById(repositoryId);
        if (!repository) {
            return;
        }

        this.repositoryToDisconnect.set(repository);
    }

    cancelDisconnect(): void {
        this.repositoryToDisconnect.set(null);
    }

    async confirmDisconnect(): Promise<void> {
        const repository = this.repositoryToDisconnect();
        if (!repository) {
            return;
        }

        await this.repositoryService.disconnectRepository(repository.id);
        this.repositoryToDisconnect.set(null);

        const maxPage = Math.max(1, Math.ceil(this.filteredRepositories().length / this.pageSize));
        if (this.page() > maxPage) {
            this.page.set(maxPage);
        }
    }

    async retry(): Promise<void> {
        await this.repositoryService.retryLoad();
    }
}
