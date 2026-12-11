import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';

export type VisibilityFilter = 'ALL' | 'PUBLIC' | 'PRIVATE';
export type StatusFilter = 'ALL' | 'ACTIVE' | 'INACTIVE';
export type SortOption = 'RECENTLY_ADDED' | 'RECENTLY_UPDATED' | 'NAME_ASC';

@Component({
    selector: 'app-repository-toolbar',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './repository-toolbar.component.html',
    styleUrl: './repository-toolbar.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryToolbarComponent {
    @Input({ required: true }) searchQuery!: string;
    @Input({ required: true }) visibility!: VisibilityFilter;
    @Input({ required: true }) status!: StatusFilter;
    @Input({ required: true }) sortBy!: SortOption;

    @Output() readonly searchQueryChange = new EventEmitter<string>();
    @Output() readonly visibilityChange = new EventEmitter<VisibilityFilter>();
    @Output() readonly statusChange = new EventEmitter<StatusFilter>();
    @Output() readonly sortByChange = new EventEmitter<SortOption>();
}
