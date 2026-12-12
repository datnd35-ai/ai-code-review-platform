export type RepositoryVisibility = 'PUBLIC' | 'PRIVATE';
export type RepositoryStatus = 'ACTIVE' | 'INACTIVE';

export interface Repository {
    id: string;
    name: string;
    fullName: string;
    description: string;
    owner: string;
    avatarUrl: string;
    visibility: RepositoryVisibility;
    defaultBranch: string;
    pullRequestCount: number;
    reviewCount: number;
    lastReviewAt: string | null;
    connectedAt: string;
    status: RepositoryStatus;
}

export interface GithubAccount {
    id: string;
    username: string;
    displayName: string;
}

export interface ConnectableRepository {
    id: string;
    name: string;
    fullName: string;
    description: string;
    owner: string;
    avatarUrl: string;
    visibility: RepositoryVisibility;
    defaultBranch: string;
    accountId?: string;
}

export interface RepositoryStats {
    totalRepositories: number;
    activeRepositories: number;
    totalPullRequests: number;
    totalReviews: number;
}
