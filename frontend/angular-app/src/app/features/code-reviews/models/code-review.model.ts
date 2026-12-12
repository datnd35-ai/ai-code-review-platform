export type ReviewSeverity = 'CRITICAL' | 'WARNING' | 'SUGGESTION';
export type ReviewStatus = 'OPEN' | 'RESOLVED';

export interface ReviewFinding {
    id: string;
    pullRequestId: string;
    repository: string;
    repositoryFullName: string;
    pullRequestNumber: number;
    pullRequestTitle: string;
    filePath: string;
    line: number;
    title: string;
    severity: ReviewSeverity;
    status: ReviewStatus;
    updatedAt: string;
}

export interface PullRequestChangeComment {
    id: string;
    author: string;
    body: string;
    filePath: string;
    line: number | null;
    createdAt: string;
}

export interface PullRequestFileChange {
    filePath: string;
    patch: string;
    comments: PullRequestChangeComment[];
}

export interface PullRequestChangeDetail {
    pullRequestId: string;
    repository: string;
    repositoryFullName: string;
    pullRequestNumber: number;
    pullRequestTitle: string;
    files: PullRequestFileChange[];
}
