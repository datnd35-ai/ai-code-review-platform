import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { DatePipe } from '@angular/common';

import { Repository } from '../../models/repository.model';

@Component({
    selector: 'app-repository-card',
    standalone: true,
    imports: [DatePipe],
    templateUrl: './repository-card.component.html',
    styleUrl: './repository-card.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryCardComponent {
    @Input({ required: true }) repository!: Repository;

    @Output() readonly viewDetails = new EventEmitter<number>();
    @Output() readonly openSettings = new EventEmitter<number>();
    @Output() readonly disconnect = new EventEmitter<number>();
}
