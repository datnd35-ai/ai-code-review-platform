import { Injectable, computed, signal } from '@angular/core';

import { PullRequestItem } from '../models/pull-request.model';

interface PullRequestApiItem {
    id: string;
    repository_id: string;
    number: number;
    title: string;
    repository: string;
    author: string;
    state: string;
    base_sha: string;
    head_sha: string;
    latest_run_title: string;
    latest_commit: string;
    latest_review_id: string | null;
    latest_review_status: string | null;
    latest_duration_sec: number;
    result_passed: number;
    result_failed: number;
    result_warnings: number;
    result_skipped: number;
    updated_at: string;
}

interface PullRequestListApiResponse {
    items: PullRequestApiItem[];
}

interface PullRequestSyncApiResponse {
    repositories_synced: number;
    pull_requests_synced: number;
}

export interface CreateAiReviewPayload {
    repositoryId: string;
    pullRequestId: string;
    pullRequestNumber: number;
    baseSha: string;
    headSha: string;
}

export interface CreateAiReviewResult {
    reviewId: string;
    status: PullRequestItem['latestReviewStatus'];
}

interface CreateAiReviewApiResponse {
    review_id: string;
    status: string;
}

interface PullRequestSummary {
    total: number;
    open: number;
    closed: number;
    merged: number;
    passed: number;
    failed: number;
    warnings: number;
    skipped: number;
}

@Injectable({
    providedIn: 'root',
})
export class PullRequestDataService {
    readonly pullRequests = signal<PullRequestItem[]>([]);
    readonly loading = signal<boolean>(false);
    readonly error = signal<string | null>(null);

    async createAiReview(payload: CreateAiReviewPayload): Promise<CreateAiReviewResult> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/code-reviews');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                repository_id: payload.repositoryId,
                pull_request_id: payload.pullRequestId,
                pull_request_number: payload.pullRequestNumber,
                base_sha: payload.baseSha,
                head_sha: payload.headSha,
            }),
        });

        if (!response.ok) {
            throw new Error(`Failed to create AI review: ${response.status}`);
        }

        const created = (await response.json()) as CreateAiReviewApiResponse;
        return {
            reviewId: created.review_id,
            status: this.toReviewStatus(created.status),
        };
    }

    async syncFromBackend(): Promise<PullRequestSyncApiResponse | null> {
        try {
            this.error.set(null);
            return await this.syncPullRequestsInBackend();
        } catch {
            this.error.set('Failed to sync pull requests from GitHub. Please check integration settings.');
            return null;
        }
    }

    async loadFromBackend(): Promise<void> {
        this.loading.set(true);
        this.error.set(null);

        try {
            const response = await this.fetchPullRequestsFromBackend();
            this.pullRequests.set(response.items.map((item) => this.mapPullRequest(item)));
        } catch {
            this.error.set('Failed to load pull requests from backend. Please try again.');
        } finally {
            this.loading.set(false);
        }
    }

    readonly summary = computed<PullRequestSummary>(() => {
        const pullRequests: PullRequestItem[] = this.pullRequests();

        const open = pullRequests.filter((item: PullRequestItem) => item.state === 'OPEN').length;
        const closed = pullRequests.filter((item: PullRequestItem) => item.state === 'CLOSED').length;
        const merged = pullRequests.filter((item: PullRequestItem) => item.state === 'MERGED').length;

        const passed = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultPassed, 0);
        const failed = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultFailed, 0);
        const warnings = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultWarnings, 0);
        const skipped = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultSkipped, 0);

        return {
            total: pullRequests.length,
            open,
            closed,
            merged,
            passed,
            failed,
            warnings,
            skipped,
        };
    });

    readonly latestUpdatedAt = computed<Date | null>(() => {
        const sorted: PullRequestItem[] = this.pullRequests()
            .slice()
            .sort((a: PullRequestItem, b: PullRequestItem) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());

        return sorted.length > 0 ? new Date(sorted[0].updatedAt) : null;
    });

    getAuthors(): string[] {
        return [...new Set(this.pullRequests().map((item: PullRequestItem) => item.author))].sort();
    }

    private async fetchPullRequestsFromBackend(): Promise<PullRequestListApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/pull-requests');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load pull requests: ${response.status}`);
        }

        return (await response.json()) as PullRequestListApiResponse;
    }

    private async syncPullRequestsInBackend(): Promise<PullRequestSyncApiResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/pull-requests/sync');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Failed to sync pull requests: ${response.status}`);
        }

        return (await response.json()) as PullRequestSyncApiResponse;
    }

    private mapPullRequest(item: PullRequestApiItem): PullRequestItem {
        return {
            id: item.id,
            repositoryId: item.repository_id,
            number: item.number,
            title: item.title,
            repository: item.repository,
            author: item.author,
            state: item.state.toUpperCase() as PullRequestItem['state'],
            baseSha: item.base_sha,
            headSha: item.head_sha,
            latestRunTitle: item.latest_run_title,
            latestCommit: item.latest_commit,
            latestReviewId: item.latest_review_id,
            latestReviewStatus: this.toReviewStatus(item.latest_review_status),
            latestDurationSec: item.latest_duration_sec,
            resultPassed: item.result_passed,
            resultFailed: item.result_failed,
            resultWarnings: item.result_warnings,
            resultSkipped: item.result_skipped,
            updatedAt: item.updated_at,
        };
    }

    private toReviewStatus(value: string | null): PullRequestItem['latestReviewStatus'] {
        if (!value) {
            return null;
        }

        const normalized = value.toUpperCase();
        if (normalized === 'PENDING' || normalized === 'RUNNING' || normalized === 'COMPLETED' || normalized === 'FAILED') {
            return normalized;
        }

        return null;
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
