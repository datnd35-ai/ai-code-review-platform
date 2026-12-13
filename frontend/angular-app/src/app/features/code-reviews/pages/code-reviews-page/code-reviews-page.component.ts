import { ChangeDetectionStrategy, Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';

import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import { PullRequestChangeComment, PullRequestChangeDetail, ReviewFinding } from '../../models/code-review.model';
import { CodeReviewDataService } from '../../services/code-review-data.service';

type DiffRowKind = 'hunk' | 'context' | 'added' | 'removed';

interface DiffRow {
    key: string;
    kind: DiffRowKind;
    oldLine: number | null;
    newLine: number | null;
    marker: string;
    content: string;
    comments: PullRequestChangeComment[];
}

@Component({
    selector: 'app-code-reviews-page',
    standalone: true,
    imports: [FormsModule, LoadingComponent],
    templateUrl: './code-reviews-page.component.html',
    styleUrl: './code-reviews-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CodeReviewsPageComponent implements OnInit {
    private readonly codeReviewDataService = inject(CodeReviewDataService);
    private readonly route = inject(ActivatedRoute);

    readonly query = signal<string>('');
    readonly severityFilter = signal<'ALL' | ReviewFinding['severity']>('ALL');
    readonly statusFilter = signal<'ALL' | ReviewFinding['status']>('OPEN');
    readonly repositoryFilter = signal<string>('ALL');
    readonly loading = signal<boolean>(false);
    readonly detailLoading = signal<boolean>(false);
    readonly error = signal<string | null>(null);

    readonly runningReview = signal<boolean>(false);

    readonly findings = signal<ReviewFinding[]>([]);
    readonly selectedFindingId = signal<string | null>(null);
    readonly selectedChangeDetail = signal<PullRequestChangeDetail | null>(null);
    readonly selectedDiffRows = signal<DiffRow[]>([]);
    readonly targetPullRequestId = signal<string | null>(null);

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

    async ngOnInit(): Promise<void> {
        this.targetPullRequestId.set(this.route.snapshot.queryParamMap.get('pullRequestId'));
        await this.reloadFindings();
    }

    async runReview(): Promise<void> {
        if (this.runningReview()) {
            return;
        }

        this.runningReview.set(true);
        await this.reloadFindings();
        this.runningReview.set(false);
    }

    async openFindingDetail(finding: ReviewFinding): Promise<void> {
        this.selectedFindingId.set(finding.id);
        this.detailLoading.set(true);

        try {
            const detail = await this.codeReviewDataService.loadPullRequestChanges(finding.pullRequestId, finding.filePath);
            this.selectedChangeDetail.set(detail);

            const file = detail.files[0];
            if (!file || !file.patch) {
                this.selectedDiffRows.set([]);
                return;
            }

            this.selectedDiffRows.set(this.buildDiffRows(file.patch, file.comments));
        } catch {
            this.selectedDiffRows.set([]);
        } finally {
            this.detailLoading.set(false);
        }
    }

    clearFilters(): void {
        this.query.set('');
        this.severityFilter.set('ALL');
        this.statusFilter.set('OPEN');
        this.repositoryFilter.set('ALL');
    }

    protected formatCommentDate(value: string): string {
        if (!value) {
            return '';
        }

        const parsed = new Date(value);
        if (Number.isNaN(parsed.getTime())) {
            return '';
        }

        return parsed.toLocaleString();
    }

    private async reloadFindings(): Promise<void> {
        this.loading.set(true);
        this.error.set(null);
        try {
            const findings = await this.codeReviewDataService.loadFindings();
            this.findings.set(findings);

            if (findings.length > 0 && !this.selectedFindingId()) {
                const targetPullRequestId = this.targetPullRequestId();
                const preferredFinding = targetPullRequestId
                    ? findings.find((finding) => finding.pullRequestId === targetPullRequestId) ?? findings[0]
                    : findings[0];

                await this.openFindingDetail(preferredFinding);
            }
        } catch {
            this.error.set('Failed to load real code review findings from backend.');
            this.findings.set([]);
            this.selectedChangeDetail.set(null);
            this.selectedDiffRows.set([]);
        } finally {
            this.loading.set(false);
        }
    }

    private buildDiffRows(patch: string, comments: PullRequestChangeComment[]): DiffRow[] {
        const rows: DiffRow[] = [];
        const commentsByLine = new Map<number, PullRequestChangeComment[]>();

        for (const comment of comments) {
            if (comment.line === null) {
                continue;
            }

            const existing = commentsByLine.get(comment.line) ?? [];
            existing.push(comment);
            commentsByLine.set(comment.line, existing);
        }

        let oldLine = 0;
        let newLine = 0;

        for (const line of patch.split('\n')) {
            if (line.startsWith('@@')) {
                const match = /@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(line);
                if (match) {
                    oldLine = Number(match[1]);
                    newLine = Number(match[2]);
                }

                rows.push({
                    key: `hunk-${rows.length}`,
                    kind: 'hunk',
                    oldLine: null,
                    newLine: null,
                    marker: '@@',
                    content: line,
                    comments: [],
                });
                continue;
            }

            if (line.startsWith('\\')) {
                continue;
            }

            const marker = line.charAt(0);
            const content = line.slice(1);

            if (marker === '+') {
                const currentNewLine = newLine;
                rows.push({
                    key: `add-${rows.length}`,
                    kind: 'added',
                    oldLine: null,
                    newLine: currentNewLine,
                    marker,
                    content,
                    comments: [...(commentsByLine.get(currentNewLine) ?? [])],
                });
                newLine += 1;
                continue;
            }

            if (marker === '-') {
                const currentOldLine = oldLine;
                rows.push({
                    key: `del-${rows.length}`,
                    kind: 'removed',
                    oldLine: currentOldLine,
                    newLine: null,
                    marker,
                    content,
                    comments: [...(commentsByLine.get(currentOldLine) ?? [])],
                });
                oldLine += 1;
                continue;
            }

            const currentOldLine = oldLine;
            const currentNewLine = newLine;
            const mergedComments = this.mergeCommentsForLines(
                commentsByLine.get(currentOldLine) ?? [],
                commentsByLine.get(currentNewLine) ?? [],
            );

            rows.push({
                key: `ctx-${rows.length}`,
                kind: 'context',
                oldLine: currentOldLine,
                newLine: currentNewLine,
                marker: marker === ' ' ? ' ' : marker,
                content,
                comments: mergedComments,
            });

            oldLine += 1;
            newLine += 1;
        }

        return rows;
    }

    private mergeCommentsForLines(
        first: PullRequestChangeComment[],
        second: PullRequestChangeComment[],
    ): PullRequestChangeComment[] {
        const merged = [...first];
        const existingIds = new Set(merged.map((comment) => comment.id));

        for (const comment of second) {
            if (!existingIds.has(comment.id)) {
                merged.push(comment);
            }
        }

        return merged;
    }
}
