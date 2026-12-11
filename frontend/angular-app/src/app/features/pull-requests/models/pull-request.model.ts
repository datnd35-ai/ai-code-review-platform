export type PullRequestState = 'OPEN' | 'MERGED' | 'DRAFT';

export interface PullRequestItem {
    id: number;
    number: number;
    title: string;
    repository: string;
    author: string;
    state: PullRequestState;
    latestRunTitle: string;
    latestCommit: string;
    latestDurationSec: number;
    resultPassed: number;
    resultFailed: number;
    resultWarnings: number;
    resultSkipped: number;
    updatedAt: string;
}
