import { Injectable } from '@angular/core';

import {
    PullRequestChangeComment,
    PullRequestChangeDetail,
    PullRequestFileChange,
    ReviewFinding,
} from '../models/code-review.model';

interface ReviewFindingApiItem {
    id: string;
    pull_request_id: string;
    repository: string;
    repository_full_name: string;
    pull_request_number: number;
    pull_request_title: string;
    file_path: string;
    line: number;
    title: string;
    severity: string;
    status: string;
    updated_at: string;
}

interface ReviewFindingsApiResponse {
    items: ReviewFindingApiItem[];
}

interface PullRequestChangeCommentApiItem {
    id: string;
    author: string;
    body: string;
    file_path: string;
    line: number | null;
    created_at: string;
}

interface PullRequestFileChangeApiItem {
    file_path: string;
    patch: string;
    comments: PullRequestChangeCommentApiItem[];
}

interface PullRequestChangeDetailApiResponse {
    pull_request_id: string;
    repository: string;
    repository_full_name: string;
    pull_request_number: number;
    pull_request_title: string;
    files: PullRequestFileChangeApiItem[];
}

@Injectable({
    providedIn: 'root',
})
export class CodeReviewDataService {
    async loadFindings(): Promise<ReviewFinding[]> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/code-reviews/findings');
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load findings: ${response.status}`);
        }

        const payload = (await response.json()) as ReviewFindingsApiResponse;
        return payload.items.map((item) => this.mapFinding(item));
    }

    async loadPullRequestChanges(pullRequestId: string, filePath: string): Promise<PullRequestChangeDetail> {
        const query = encodeURIComponent(filePath);
        const backendApiUrl = this.resolveBackendApiUrl(
            `/api/v1/code-reviews/pull-requests/${pullRequestId}/changes?file_path=${query}`,
        );
        const response = await fetch(backendApiUrl);

        if (!response.ok) {
            throw new Error(`Failed to load pull request changes: ${response.status}`);
        }

        return this.mapPullRequestChangeDetail((await response.json()) as PullRequestChangeDetailApiResponse);
    }

    private mapFinding(item: ReviewFindingApiItem): ReviewFinding {
        return {
            id: item.id,
            pullRequestId: item.pull_request_id,
            repository: item.repository,
            repositoryFullName: item.repository_full_name,
            pullRequestNumber: item.pull_request_number,
            pullRequestTitle: item.pull_request_title,
            filePath: item.file_path,
            line: item.line,
            title: item.title,
            severity: this.toSeverity(item.severity),
            status: this.toStatus(item.status),
            updatedAt: item.updated_at,
        };
    }

    private mapPullRequestChangeDetail(item: PullRequestChangeDetailApiResponse): PullRequestChangeDetail {
        return {
            pullRequestId: item.pull_request_id,
            repository: item.repository,
            repositoryFullName: item.repository_full_name,
            pullRequestNumber: item.pull_request_number,
            pullRequestTitle: item.pull_request_title,
            files: item.files.map((file) => this.mapFileChange(file)),
        };
    }

    private mapFileChange(item: PullRequestFileChangeApiItem): PullRequestFileChange {
        return {
            filePath: item.file_path,
            patch: item.patch,
            comments: item.comments.map((comment) => this.mapComment(comment)),
        };
    }

    private mapComment(item: PullRequestChangeCommentApiItem): PullRequestChangeComment {
        return {
            id: item.id,
            author: item.author,
            body: item.body,
            filePath: item.file_path,
            line: item.line,
            createdAt: item.created_at,
        };
    }

    private toSeverity(value: string): ReviewFinding['severity'] {
        const normalized = value.toUpperCase();
        if (normalized === 'CRITICAL') {
            return 'CRITICAL';
        }
        if (normalized === 'WARNING') {
            return 'WARNING';
        }
        return 'SUGGESTION';
    }

    private toStatus(value: string): ReviewFinding['status'] {
        return value.toUpperCase() === 'RESOLVED' ? 'RESOLVED' : 'OPEN';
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
