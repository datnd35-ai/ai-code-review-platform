import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { PullRequestDataService } from '../../../pull-requests/services/pull-request-data.service';

interface ReviewFinding {
    id: string;
    severity: 'CRITICAL' | 'WARNING' | 'SUGGESTION';
    repository: string;
    pullRequestNumber: number;
    filePath: string;
    line: number;
    title: string;
    status: 'OPEN' | 'RESOLVED';
    updatedAt: string;
}

@Component({
    selector: 'app-code-reviews-page',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './code-reviews-page.component.html',
    styleUrl: './code-reviews-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CodeReviewsPageComponent {
    private readonly pullRequestDataService = inject(PullRequestDataService);

    readonly query = signal<string>('');
    readonly severityFilter = signal<'ALL' | ReviewFinding['severity']>('ALL');
    readonly statusFilter = signal<'ALL' | ReviewFinding['status']>('OPEN');
    readonly repositoryFilter = signal<string>('ALL');

    readonly runningReview = signal<boolean>(false);
    readonly executionLogs = signal<string[]>([
        '[GATE] Workspace initialized',
        '[TOOL] Static analyzers are ready',
        '[EXECUTION] Waiting for trigger...',
    ]);

    readonly findings = signal<ReviewFinding[]>(this.createInitialFindings());

    readonly repositories = computed(() =>
        [...new Set(this.findings().map((finding: ReviewFinding) => finding.repository))].sort(),
    );

    readonly filteredFindings = computed(() => {
        const query = this.query().trim().toLowerCase();
        const severityFilter = this.severityFilter();
        const statusFilter = this.statusFilter();
        const repositoryFilter = this.repositoryFilter();

        return this.findings().filter((finding: ReviewFinding) => {
            const matchesQuery =
                query.length === 0 ||
                finding.title.toLowerCase().includes(query) ||
                finding.filePath.toLowerCase().includes(query) ||
                finding.repository.toLowerCase().includes(query) ||
                `#${finding.pullRequestNumber}`.includes(query);

            const matchesSeverity = severityFilter === 'ALL' || finding.severity === severityFilter;
            const matchesStatus = statusFilter === 'ALL' || finding.status === statusFilter;
            const matchesRepository = repositoryFilter === 'ALL' || finding.repository === repositoryFilter;

            return matchesQuery && matchesSeverity && matchesStatus && matchesRepository;
        });
    });

    readonly summary = computed(() => {
        const findings = this.filteredFindings();
        return {
            critical: findings.filter((finding) => finding.severity === 'CRITICAL' && finding.status === 'OPEN').length,
            warning: findings.filter((finding) => finding.severity === 'WARNING' && finding.status === 'OPEN').length,
            suggestion: findings.filter((finding) => finding.severity === 'SUGGESTION' && finding.status === 'OPEN').length,
            open: findings.filter((finding) => finding.status === 'OPEN').length,
        };
    });

    runReview(): void {
        if (this.runningReview()) {
            return;
        }

        this.runningReview.set(true);
        this.executionLogs.update((logs) => [...logs, '[GATE] Manual review triggered']);

        window.setTimeout(() => {
            this.executionLogs.update((logs) => [
                ...logs,
                '[TOOL] Rule checks executed: lint, complexity, secure-patterns',
                `[EXECUTION] Findings refreshed (${this.findings().length} items)`,
                '[REPLY] Review run completed successfully',
            ]);
            this.runningReview.set(false);
        }, 700);
    }

    toggleFindingStatus(findingId: string): void {
        this.findings.update((findings) =>
            findings.map((finding) =>
                finding.id === findingId
                    ? {
                        ...finding,
                        status: finding.status === 'OPEN' ? 'RESOLVED' : 'OPEN',
                    }
                    : finding,
            ),
        );
    }

    clearFilters(): void {
        this.query.set('');
        this.severityFilter.set('ALL');
        this.statusFilter.set('OPEN');
        this.repositoryFilter.set('ALL');
    }

    private createInitialFindings(): ReviewFinding[] {
        return this.pullRequestDataService
            .pullRequests()
            .flatMap((pullRequest) => {
                const findings: ReviewFinding[] = [];

                if (pullRequest.resultFailed > 0) {
                    findings.push({
                        id: `pr-${pullRequest.id}-critical`,
                        severity: 'CRITICAL',
                        repository: pullRequest.repository,
                        pullRequestNumber: pullRequest.number,
                        filePath: 'src/services/review-runner.ts',
                        line: 42,
                        title: `Failed checks detected in CI for PR #${pullRequest.number}`,
                        status: 'OPEN',
                        updatedAt: pullRequest.updatedAt,
                    });
                }

                if (pullRequest.resultWarnings > 0) {
                    findings.push({
                        id: `pr-${pullRequest.id}-warning`,
                        severity: 'WARNING',
                        repository: pullRequest.repository,
                        pullRequestNumber: pullRequest.number,
                        filePath: 'src/modules/pipeline/retry-policy.ts',
                        line: 18,
                        title: `Warnings reported in latest run for PR #${pullRequest.number}`,
                        status: 'OPEN',
                        updatedAt: pullRequest.updatedAt,
                    });
                }

                findings.push({
                    id: `pr-${pullRequest.id}-suggestion`,
                    severity: 'SUGGESTION',
                    repository: pullRequest.repository,
                    pullRequestNumber: pullRequest.number,
                    filePath: 'src/components/review-summary.component.ts',
                    line: 27,
                    title: `Consider reducing review duration (${pullRequest.latestDurationSec}s) with parallel checks`,
                    status: pullRequest.state === 'MERGED' ? 'RESOLVED' : 'OPEN',
                    updatedAt: pullRequest.updatedAt,
                });

                return findings;
            })
            .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
    }
}
