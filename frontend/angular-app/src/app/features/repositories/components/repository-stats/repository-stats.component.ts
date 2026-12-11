import { ChangeDetectionStrategy, Component, Input } from '@angular/core';

import { RepositoryStats } from '../../models/repository.model';

@Component({
    selector: 'app-repository-stats',
    standalone: true,
    templateUrl: './repository-stats.component.html',
    styleUrl: './repository-stats.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryStatsComponent {
    @Input({ required: true }) stats!: RepositoryStats;
}
