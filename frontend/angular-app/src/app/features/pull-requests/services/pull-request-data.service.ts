import { Injectable, computed, signal } from '@angular/core';

import pullRequestsMockData from '../mock-data/pull-requests.mock.json';
import { PullRequestItem } from '../models/pull-request.model';

interface PullRequestSummary {
    total: number;
    open: number;
    draft: number;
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
    readonly pullRequests = signal<PullRequestItem[]>(pullRequestsMockData as PullRequestItem[]);

    readonly summary = computed<PullRequestSummary>(() => {
        const pullRequests: PullRequestItem[] = this.pullRequests();

        const open = pullRequests.filter((item: PullRequestItem) => item.state === 'OPEN').length;
        const draft = pullRequests.filter((item: PullRequestItem) => item.state === 'DRAFT').length;
        const merged = pullRequests.filter((item: PullRequestItem) => item.state === 'MERGED').length;

        const passed = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultPassed, 0);
        const failed = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultFailed, 0);
        const warnings = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultWarnings, 0);
        const skipped = pullRequests.reduce((total: number, item: PullRequestItem) => total + item.resultSkipped, 0);

        return {
            total: pullRequests.length,
            open,
            draft,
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
}
