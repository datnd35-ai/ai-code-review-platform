import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

interface PullRequestItem {
    id: number;
    title: string;
    repository: string;
    author: string;
    reviewStatus: 'PENDING' | 'IN_REVIEW' | 'COMPLETED';
    aiExecutionStatus: 'QUEUED' | 'RUNNING' | 'DONE' | 'FAILED';
    criticalIssueCount: number;
    warningCount: number;
    updatedAt: string;
}

@Component({
    selector: 'app-pull-requests-page',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './pull-requests-page.component.html',
    styleUrl: './pull-requests-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PullRequestsPageComponent {
    readonly pullRequests = signal<PullRequestItem[]>([]);

    readonly repositoryFilter = signal<string>('ALL');
    readonly authorFilter = signal<string>('ALL');
    readonly reviewStatusFilter = signal<string>('ALL');
    readonly aiStatusFilter = signal<string>('ALL');

    readonly filteredPullRequests = computed<PullRequestItem[]>(() => {
        const repositoryFilter = this.repositoryFilter();
        const authorFilter = this.authorFilter();
        const reviewStatusFilter = this.reviewStatusFilter();
        const aiStatusFilter = this.aiStatusFilter();

        return this.pullRequests().filter((item: PullRequestItem) => {
            const matchRepository = repositoryFilter === 'ALL' || item.repository === repositoryFilter;
            const matchAuthor = authorFilter === 'ALL' || item.author === authorFilter;
            const matchReview = reviewStatusFilter === 'ALL' || item.reviewStatus === reviewStatusFilter;
            const matchAi = aiStatusFilter === 'ALL' || item.aiExecutionStatus === aiStatusFilter;
            return matchRepository && matchAuthor && matchReview && matchAi;
        });
    });

    readonly repositories = computed<string[]>(() =>
        [...new Set(this.pullRequests().map((item: PullRequestItem) => item.repository))].sort(),
    );

    readonly authors = computed<string[]>(() =>
        [...new Set(this.pullRequests().map((item: PullRequestItem) => item.author))].sort(),
    );
}
