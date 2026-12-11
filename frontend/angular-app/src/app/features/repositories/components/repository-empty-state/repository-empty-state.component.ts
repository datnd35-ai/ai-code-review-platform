import { ChangeDetectionStrategy, Component, EventEmitter, Output } from '@angular/core';

@Component({
    selector: 'app-repository-empty-state',
    standalone: true,
    templateUrl: './repository-empty-state.component.html',
    styleUrl: './repository-empty-state.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryEmptyStateComponent {
    @Output() readonly connect = new EventEmitter<void>();
}
