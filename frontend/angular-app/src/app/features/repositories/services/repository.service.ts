import { Injectable, computed, signal } from '@angular/core';

import {
    ConnectableRepository,
    GithubAccount,
    Repository,
    RepositoryStats,
    RepositoryStatus,
    RepositoryVisibility,
} from '../models/repository.model';

@Injectable({
    providedIn: 'root',
})
export class RepositoryService {
    readonly repositories = signal<Repository[]>([]);
    readonly loading = signal<boolean>(false);
    readonly error = signal<string | null>(null);

    readonly githubAccounts = signal<GithubAccount[]>([
        { id: 'acc-1', username: 'tyaga001', displayName: 'Tyaga Organization' },
        { id: 'acc-2', username: 'acme-dev', displayName: 'ACME Engineering' },
    ]);

    private readonly catalog = signal<ConnectableRepository[]>([
        {
            id: 'catalog-frontend-angular',
            name: 'frontend-angular',
            fullName: 'tyaga001/frontend-angular',
            description: 'Angular workspace for AI code review dashboard UI.',
            owner: 'tyaga001',
            avatarUrl: 'https://avatars.githubusercontent.com/u/583231?v=4',
            visibility: 'PUBLIC',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-ecommerce-api',
            name: 'ecommerce-api',
            fullName: 'tyaga001/ecommerce-api',
            description: 'Python FastAPI backend for ecommerce domain services.',
            owner: 'tyaga001',
            avatarUrl: 'https://avatars.githubusercontent.com/u/9919?v=4',
            visibility: 'PRIVATE',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-ai-agent-platform',
            name: 'ai-agent-platform',
            fullName: 'tyaga001/ai-agent-platform',
            description: 'Reusable multi-agent orchestration platform and tool runtime.',
            owner: 'tyaga001',
            avatarUrl: 'https://avatars.githubusercontent.com/u/6154722?v=4',
            visibility: 'PUBLIC',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-payment-service',
            name: 'payment-service',
            fullName: 'acme-dev/payment-service',
            description: 'Payment microservice with event-driven settlement workflows.',
            owner: 'acme-dev',
            avatarUrl: 'https://avatars.githubusercontent.com/u/69631?v=4',
            visibility: 'PRIVATE',
            defaultBranch: 'master',
        },
        {
            id: 'catalog-admin-dashboard',
            name: 'admin-dashboard',
            fullName: 'acme-dev/admin-dashboard',
            description: 'Internal admin dashboard for monitoring platform operations.',
            owner: 'acme-dev',
            avatarUrl: 'https://avatars.githubusercontent.com/u/1756963?v=4',
            visibility: 'PUBLIC',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-notification-service',
            name: 'notification-service',
            fullName: 'acme-dev/notification-service',
            description: 'Notification service for email, in-app, and webhook events.',
            owner: 'acme-dev',
            avatarUrl: 'https://avatars.githubusercontent.com/u/1342004?v=4',
            visibility: 'PRIVATE',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-data-pipeline',
            name: 'data-pipeline',
            fullName: 'acme-dev/data-pipeline',
            description: 'Batch data pipelines for analytics and reporting workloads.',
            owner: 'acme-dev',
            avatarUrl: 'https://avatars.githubusercontent.com/u/6154722?v=4',
            visibility: 'PRIVATE',
            defaultBranch: 'main',
        },
        {
            id: 'catalog-iac-terraform',
            name: 'iac-terraform',
            fullName: 'tyaga001/iac-terraform',
            description: 'Infrastructure provisioning with Terraform modules.',
            owner: 'tyaga001',
            avatarUrl: 'https://avatars.githubusercontent.com/u/69631?v=4',
            visibility: 'PUBLIC',
            defaultBranch: 'main',
        },
    ]);

    readonly stats = computed<RepositoryStats>(() => {
        const repositories = this.repositories();
        const activeRepositories = repositories.filter((repository: Repository) => repository.status === 'ACTIVE').length;

        return {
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
        };
    });

    readonly connectableRepositories = computed<ConnectableRepository[]>(() => {
        const connectedFullNames = new Set(this.repositories().map((repository: Repository) => repository.fullName));
        return this.catalog().filter(
            (repository: ConnectableRepository) => !connectedFullNames.has(repository.fullName),
        );
    });

    loadMockData(): void {
        if (this.repositories().length > 0) {
            return;
        }

        this.loading.set(true);
        this.error.set(null);

        window.setTimeout(() => {
            try {
                this.repositories.set([
                    {
                        id: 1,
                        name: 'frontend-angular',
                        fullName: 'tyaga001/frontend-angular',
                        description: 'Angular workspace for AI code review dashboard UI.',
                        owner: 'tyaga001',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/583231?v=4',
                        visibility: 'PUBLIC',
                        defaultBranch: 'main',
                        pullRequestCount: 34,
                        reviewCount: 91,
                        lastReviewAt: '2026-12-10T09:30:00Z',
                        connectedAt: '2026-10-12T08:20:00Z',
                        status: 'ACTIVE',
                    },
                    {
                        id: 2,
                        name: 'ecommerce-api',
                        fullName: 'tyaga001/ecommerce-api',
                        description: 'Python FastAPI backend for ecommerce domain services.',
                        owner: 'tyaga001',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/9919?v=4',
                        visibility: 'PRIVATE',
                        defaultBranch: 'main',
                        pullRequestCount: 27,
                        reviewCount: 74,
                        lastReviewAt: '2026-12-09T14:12:00Z',
                        connectedAt: '2026-10-20T13:15:00Z',
                        status: 'ACTIVE',
                    },
                    {
                        id: 3,
                        name: 'ai-agent-platform',
                        fullName: 'tyaga001/ai-agent-platform',
                        description: 'Reusable multi-agent orchestration platform and tool runtime.',
                        owner: 'tyaga001',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/6154722?v=4',
                        visibility: 'PUBLIC',
                        defaultBranch: 'main',
                        pullRequestCount: 19,
                        reviewCount: 48,
                        lastReviewAt: '2026-12-08T17:45:00Z',
                        connectedAt: '2026-11-02T10:00:00Z',
                        status: 'INACTIVE',
                    },
                    {
                        id: 4,
                        name: 'payment-service',
                        fullName: 'acme-dev/payment-service',
                        description: 'Payment microservice with event-driven settlement workflows.',
                        owner: 'acme-dev',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/69631?v=4',
                        visibility: 'PRIVATE',
                        defaultBranch: 'master',
                        pullRequestCount: 43,
                        reviewCount: 102,
                        lastReviewAt: '2026-12-11T03:21:00Z',
                        connectedAt: '2026-09-11T09:00:00Z',
                        status: 'ACTIVE',
                    },
                    {
                        id: 5,
                        name: 'admin-dashboard',
                        fullName: 'acme-dev/admin-dashboard',
                        description: 'Internal admin dashboard for monitoring platform operations.',
                        owner: 'acme-dev',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/1756963?v=4',
                        visibility: 'PUBLIC',
                        defaultBranch: 'main',
                        pullRequestCount: 11,
                        reviewCount: 23,
                        lastReviewAt: '2026-12-05T05:10:00Z',
                        connectedAt: '2026-08-19T15:40:00Z',
                        status: 'INACTIVE',
                    },
                    {
                        id: 6,
                        name: 'notification-service',
                        fullName: 'acme-dev/notification-service',
                        description: 'Notification service for email, in-app, and webhook events.',
                        owner: 'acme-dev',
                        avatarUrl: 'https://avatars.githubusercontent.com/u/1342004?v=4',
                        visibility: 'PRIVATE',
                        defaultBranch: 'main',
                        pullRequestCount: 31,
                        reviewCount: 67,
                        lastReviewAt: null,
                        connectedAt: '2026-11-15T12:05:00Z',
                        status: 'ACTIVE',
                    },
                ]);
            } catch {
                this.error.set('Failed to load repositories. Please try again.');
            } finally {
                this.loading.set(false);
            }
        }, 500);
    }

    retryLoad(): void {
        this.repositories.set([]);
        this.loadMockData();
    }

    connectRepositories(selectedRepositories: ConnectableRepository[]): void {
        if (selectedRepositories.length === 0) {
            return;
        }

        const nextId = this.repositories().reduce(
            (maxId: number, repository: Repository) => Math.max(maxId, repository.id),
            0,
        );
        const connectedAt = new Date().toISOString();

        const mappedRepositories: Repository[] = selectedRepositories.map((repository, index) => ({
            id: nextId + index + 1,
            name: repository.name,
            fullName: repository.fullName,
            description: repository.description,
            owner: repository.owner,
            avatarUrl: repository.avatarUrl,
            visibility: repository.visibility,
            defaultBranch: repository.defaultBranch,
            pullRequestCount: 0,
            reviewCount: 0,
            lastReviewAt: null,
            connectedAt,
            status: 'ACTIVE',
        }));

        this.repositories.update((repositories: Repository[]) => [...mappedRepositories, ...repositories]);
    }

    disconnectRepository(repositoryId: number): void {
        this.repositories.update((repositories: Repository[]) =>
            repositories.filter((repository: Repository) => repository.id !== repositoryId),
        );
    }

    setRepositoryStatus(repositoryId: number, status: RepositoryStatus): void {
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
    }

    getRepositoryById(repositoryId: number): Repository | undefined {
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
}
