import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { RepositoryService } from '../../services/repository.service';

@Component({
    selector: 'app-repository-detail-page',
    standalone: true,
    imports: [RouterLink],
    templateUrl: './repository-detail-page.component.html',
    styleUrl: './repository-detail-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryDetailPageComponent {
    private readonly route = inject(ActivatedRoute);
    private readonly repositoryService = inject(RepositoryService);

    readonly repositoryId = Number(this.route.snapshot.paramMap.get('id'));
    readonly repository = computed(() => this.repositoryService.getRepositoryById(this.repositoryId));
}
