import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

import { ExecutionLogEntry } from '../../models/pipeline.models';

@Component({
    selector: 'app-execution-logs',
    standalone: true,
    imports: [CommonModule],
    templateUrl: './execution-logs.component.html',
    styleUrl: './execution-logs.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ExecutionLogsComponent {
    @Input({ required: true }) logs: ExecutionLogEntry[] = [];

    trackByIndex(index: number): number {
        return index;
    }
}
