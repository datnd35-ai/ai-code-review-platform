import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
    selector: 'app-review-history-page',
    standalone: true,
    templateUrl: './review-history-page.component.html',
    styleUrl: './review-history-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReviewHistoryPageComponent { }
