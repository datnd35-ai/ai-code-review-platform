import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { DatePipe } from '@angular/common';

import { Repository } from '../../models/repository.model';
import { RepositoryCardComponent } from '../repository-card/repository-card.component';

@Component({
    selector: 'app-repository-table',
    standalone: true,
    imports: [DatePipe, RepositoryCardComponent],
    templateUrl: './repository-table.component.html',
    styleUrl: './repository-table.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryTableComponent {
    @Input({ required: true }) repositories: Repository[] = [];
    @Input({ required: true }) page: number = 1;
    @Input({ required: true }) pageSize: number = 5;
    @Input({ required: true }) totalItems: number = 0;

    @Output() readonly viewDetails = new EventEmitter<number>();
    @Output() readonly openSettings = new EventEmitter<number>();
    @Output() readonly disconnect = new EventEmitter<number>();
    @Output() readonly pageChange = new EventEmitter<number>();

    get totalPages(): number {
        return Math.max(1, Math.ceil(this.totalItems / this.pageSize));
    }

    previousPage(): void {
        if (this.page > 1) {
            this.pageChange.emit(this.page - 1);
        }
    }

    nextPage(): void {
        if (this.page < this.totalPages) {
            this.pageChange.emit(this.page + 1);
        }
    }
}
