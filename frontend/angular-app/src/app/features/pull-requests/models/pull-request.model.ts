export type PullRequestState = 'OPEN' | 'CLOSED' | 'MERGED';

export interface PullRequestItem {
    id: string;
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
