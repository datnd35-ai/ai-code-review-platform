import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output, computed } from '@angular/core';
import { CommonModule } from '@angular/common';

import {
    ExecutionPanelTab,
    ExecutionRunSummary,
    PipelineExecutionState,
    PipelineNode,
} from '../../models/pipeline.models';
import { ExecutionLogsComponent } from '../execution-logs/execution-logs.component';
import { PipelineOverviewComponent } from '../pipeline-overview/pipeline-overview.component';

@Component({
    selector: 'app-pipeline-execution-panel',
    standalone: true,
    imports: [CommonModule, ExecutionLogsComponent, PipelineOverviewComponent],
    templateUrl: './pipeline-execution-panel.component.html',
    styleUrl: './pipeline-execution-panel.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PipelineExecutionPanelComponent {
    @Input({ required: true }) execution!: PipelineExecutionState;
    @Input({ required: true }) runHistory: ExecutionRunSummary[] = [];
    @Input({ required: true }) nodes: PipelineNode[] = [];
    @Input({ required: true }) selectedTab: ExecutionPanelTab = 'logs';

    @Output() readonly tabChange = new EventEmitter<ExecutionPanelTab>();

    readonly nodeResults = computed(() => Object.values(this.execution.nodeResults));
}
