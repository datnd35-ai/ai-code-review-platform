import { ChangeDetectionStrategy, Component } from '@angular/core';

@Component({
    selector: 'app-settings-page',
    standalone: true,
    templateUrl: './settings-page.component.html',
    styleUrl: './settings-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SettingsPageComponent { }
