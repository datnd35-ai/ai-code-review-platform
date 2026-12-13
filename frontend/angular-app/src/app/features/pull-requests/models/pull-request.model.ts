export type PullRequestState = 'OPEN' | 'CLOSED' | 'MERGED';
export type PullRequestReviewStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export interface PullRequestItem {
    id: string;
    repositoryId: string;
    number: number;
    title: string;
    repository: string;
    author: string;
    state: PullRequestState;
    baseSha: string;
    headSha: string;
    latestRunTitle: string;
    latestCommit: string;
    latestReviewId: string | null;
    latestReviewStatus: PullRequestReviewStatus | null;
    latestDurationSec: number;
    resultPassed: number;
    resultFailed: number;
    resultWarnings: number;
    resultSkipped: number;
    updatedAt: string;
}
