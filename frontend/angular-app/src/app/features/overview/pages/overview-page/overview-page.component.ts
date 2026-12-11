import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
    selector: 'app-overview-page',
    standalone: true,
    templateUrl: './overview-page.component.html',
    styleUrl: './overview-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OverviewPageComponent { }
