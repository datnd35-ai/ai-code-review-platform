import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { RouterLink } from '@angular/router';

import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import { Repository } from '../../../repositories/models/repository.model';
import { RepositoryService } from '../../../repositories/services/repository.service';
import { PullRequestDataService } from '../../../pull-requests/services/pull-request-data.service';

@Component({
    selector: 'app-overview-page',
    standalone: true,
    imports: [RouterLink, LoadingComponent],
    templateUrl: './overview-page.component.html',
    styleUrl: './overview-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OverviewPageComponent {
    private readonly repositoryService = inject(RepositoryService);
    private readonly pullRequestDataService = inject(PullRequestDataService);

    readonly loading = this.repositoryService.loading;
    readonly repositoryStats = this.repositoryService.stats;
    readonly pullRequestSummary = this.pullRequestDataService.summary;

    readonly topRepositories = computed(() =>
        this.repositoryService
            .repositories()
            .slice()
            .sort((a: Repository, b: Repository) => b.pullRequestCount - a.pullRequestCount)
            .slice(0, 4),
    );

    readonly latestAlerts = computed(() =>
        this.pullRequestDataService
            .pullRequests()
            .filter((item) => item.resultFailed > 0 || item.resultWarnings > 0)
            .slice()
            .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime())
            .slice(0, 5),
    );

    constructor() {
        this.repositoryService.loadMockData();
    }

    formatDate(value: string): string {
        const date = new Date(value);
        return date.toLocaleString();
    }
}
