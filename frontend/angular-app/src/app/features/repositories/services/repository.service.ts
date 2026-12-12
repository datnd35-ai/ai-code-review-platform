import { Injectable, signal } from '@angular/core';

import {
    ConnectableRepository,
    GithubAccount,
    Repository,
    RepositoryStats,
    RepositoryStatus,
    RepositoryVisibility,
} from '../models/repository.model';

interface RepositoryApiItem {
    id: string;
    name: string;
    full_name: string;
    description: string;
    owner: string;
    avatar_url: string;
    visibility: string;
    default_branch: string;
    pull_request_count: number;
    review_count: number;
    last_review_at: string | null;
    connected_at: string;
    status: string;
}

interface RepositoryApiStats {
    total_repositories: number;
    active_repositories: number;
    total_pull_requests: number;
    total_reviews: number;
}

interface RepositoryListApiResponse {
    stats: RepositoryApiStats;
    items: RepositoryApiItem[];
}

interface GithubAccountApiItem {
    id: string;
    username: string;
    display_name: string;
}

interface ConnectableRepositoryApiItem {
    id: string;
    name: string;
    full_name: string;
    description: string;
    owner: string;
    avatar_url: string;
    visibility: string;
    default_branch: string;
    account_id: string;
}

interface RepositoryBulkConnectApiResponse {
    connected_count: number;
}

@Injectable({
    providedIn: 'root',
})
export class RepositoryService {
    readonly repositories = signal<Repository[]>([]);
    readonly loading = signal<boolean>(false);
    readonly error = signal<string | null>(null);

    readonly githubAccounts = signal<GithubAccount[]>([]);
    readonly connectableRepositories = signal<ConnectableRepository[]>([]);

    readonly stats = signal<RepositoryStats>({
        totalRepositories: 0,
        activeRepositories: 0,
        totalPullRequests: 0,
        totalReviews: 0,
    });

    async loadMockData(): Promise<void> {
        if (this.repositories().length > 0 && !this.error()) {
            return;
        }

        this.loading.set(true);
        this.error.set(null);

        try {
            const response = await this.fetchRepositoriesFromBackend();
            this.repositories.set(response.items.map((item) => this.mapRepositoryItem(item)));
            this.stats.set(this.mapStats(response.stats));
            await this.loadConnectableData();
        } catch {
            this.error.set('Failed to load repositories from backend. Please try again.');
        } finally {
            this.loading.set(false);
        }
    }

    async retryLoad(): Promise<void> {
        this.repositories.set([]);
        await this.loadMockData();
    }

    async loadConnectableData(): Promise<void> {
        try {
            const [accounts, repositories] = await Promise.all([
                this.fetchGithubAccountsFromBackend(),
                this.fetchConnectableRepositoriesFromBackend(),
            ]);

            this.githubAccounts.set(accounts.map((item) => this.mapGithubAccount(item)));
            this.connectableRepositories.set(repositories.map((item) => this.mapConnectableRepository(item)));
        } catch {
            this.error.set('Failed to load connectable repositories from backend. Please try again.');
        }
    }

    async connectRepositories(selectedRepositories: ConnectableRepository[]): Promise<void> {
        if (selectedRepositories.length === 0) {
            return;
        }

        try {
            await this.connectRepositoriesInBackend(selectedRepositories.map((repository) => repository.id));
            await this.loadMockData();
        } catch {
            this.error.set('Failed to connect repositories. Please try again.');
        }
    }

    async disconnectRepository(repositoryId: string): Promise<void> {
        try {
            await this.disconnectRepositoryInBackend(repositoryId);
            this.repositories.update((repositories: Repository[]) =>
                repositories.filter((repository: Repository) => repository.id !== repositoryId),
            );
            this.recomputeStatsFromSignal();
        } catch {
            this.error.set('Failed to disconnect repository. Please try again.');
        }
    }

    async setRepositoryStatus(repositoryId: string, status: RepositoryStatus): Promise<void> {
        try {
            await this.updateRepositoryStatusInBackend(repositoryId, status);
            this.repositories.update((repositories: Repository[]) =>
                repositories.map((repository: Repository) =>
                    repository.id === repositoryId
                        ? {
                            ...repository,
                            status,
                        }
                        : repository,
                ),
            );
            this.recomputeStatsFromSignal();
        } catch {
            this.error.set('Failed to update repository status. Please try again.');
        }
    }

    getRepositoryById(repositoryId: string): Repository | undefined {
        return this.repositories().find((repository: Repository) => repository.id === repositoryId);
    }

    filterByVisibility(repositories: Repository[], visibility: RepositoryVisibility | 'ALL'): Repository[] {
        if (visibility === 'ALL') {
            return repositories;
        }

        return repositories.filter((repository) => repository.visibility === visibility);
    }

    filterByStatus(repositories: Repository[], status: RepositoryStatus | 'ALL'): Repository[] {
        if (status === 'ALL') {
            return repositories;
        }

        return repositories.filter((repository) => repository.status === status);
    }

    private async fetchRepositoriesFromBackend(): Promise<RepositoryListApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/repositories');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load repositories: ${response.status}`);
        }

        return (await response.json()) as RepositoryListApiResponse;
    }

    private async fetchGithubAccountsFromBackend(): Promise<GithubAccountApiItem[]> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/repositories/github-accounts');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load github accounts: ${response.status}`);
        }

        return (await response.json()) as GithubAccountApiItem[];
    }

    private async fetchConnectableRepositoriesFromBackend(): Promise<ConnectableRepositoryApiItem[]> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/repositories/connectable');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load connectable repositories: ${response.status}`);
        }

        return (await response.json()) as ConnectableRepositoryApiItem[];
    }

    private async connectRepositoriesInBackend(repositoryIds: string[]): Promise<void> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/repositories/connect');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ repository_ids: repositoryIds }),
        });

        if (!response.ok) {
            throw new Error(`Failed to connect repositories: ${response.status}`);
        }

        await response.json() as RepositoryBulkConnectApiResponse;
    }

    private async updateRepositoryStatusInBackend(repositoryId: string, status: RepositoryStatus): Promise<void> {
        const backendApiUrl = this.resolveBackendApiUrl(`/api/v1/repositories/${repositoryId}/status`);
        const response = await fetch(backendApiUrl, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ status }),
        });

        if (!response.ok) {
            throw new Error(`Failed to update repository status: ${response.status}`);
        }
    }

    private async disconnectRepositoryInBackend(repositoryId: string): Promise<void> {
        const backendApiUrl = this.resolveBackendApiUrl(`/api/v1/repositories/${repositoryId}`);
        const response = await fetch(backendApiUrl, {
            method: 'DELETE',
        });

        if (!response.ok && response.status !== 204) {
            throw new Error(`Failed to disconnect repository: ${response.status}`);
        }
    }

    private mapRepositoryItem(item: RepositoryApiItem): Repository {
        return {
            id: item.id,
            name: item.name,
            fullName: item.full_name,
            description: item.description,
            owner: item.owner,
            avatarUrl: item.avatar_url,
            visibility: item.visibility.toUpperCase() === 'PUBLIC' ? 'PUBLIC' : 'PRIVATE',
            defaultBranch: item.default_branch,
            pullRequestCount: item.pull_request_count,
            reviewCount: item.review_count,
            lastReviewAt: item.last_review_at,
            connectedAt: item.connected_at,
            status: item.status.toUpperCase() === 'ACTIVE' ? 'ACTIVE' : 'INACTIVE',
        };
    }

    private mapGithubAccount(item: GithubAccountApiItem): GithubAccount {
        return {
            id: item.id,
            username: item.username,
            displayName: item.display_name,
        };
    }

    private mapConnectableRepository(item: ConnectableRepositoryApiItem): ConnectableRepository {
        return {
            id: item.id,
            name: item.name,
            fullName: item.full_name,
            description: item.description,
            owner: item.owner,
            avatarUrl: item.avatar_url,
            visibility: item.visibility.toUpperCase() === 'PUBLIC' ? 'PUBLIC' : 'PRIVATE',
            defaultBranch: item.default_branch,
            accountId: item.account_id,
        };
    }

    private mapStats(stats: RepositoryApiStats): RepositoryStats {
        return {
            totalRepositories: stats.total_repositories,
            activeRepositories: stats.active_repositories,
            totalPullRequests: stats.total_pull_requests,
            totalReviews: stats.total_reviews,
        };
    }

    private recomputeStatsFromSignal(): void {
        const repositories = this.repositories();
        const activeRepositories = repositories.filter((repository: Repository) => repository.status === 'ACTIVE').length;

        this.stats.set({
            totalRepositories: repositories.length,
            activeRepositories,
            totalPullRequests: repositories.reduce(
                (total: number, repository: Repository) => total + repository.pullRequestCount,
                0,
            ),
            totalReviews: repositories.reduce(
                (total: number, repository: Repository) => total + repository.reviewCount,
                0,
            ),
        });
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
}
