import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

import { ExecutionRunSummary, PipelineExecutionState, PipelineNode } from '../../models/pipeline.models';

@Component({
    selector: 'app-pipeline-overview',
    standalone: true,
    imports: [CommonModule],
    templateUrl: './pipeline-overview.component.html',
    styleUrl: './pipeline-overview.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PipelineOverviewComponent {
    @Input({ required: true }) execution!: PipelineExecutionState;
    @Input({ required: true }) runHistory: ExecutionRunSummary[] = [];
    @Input({ required: true }) nodes: PipelineNode[] = [];

    currentNodeName(): string {
        if (!this.execution.currentNodeId) {
            return 'None';
        }

        return this.nodes.find((node) => node.id === this.execution.currentNodeId)?.name ?? 'Unknown';
    }

    trackByRun(run: ExecutionRunSummary): string {
        return run.id;
    }
}
