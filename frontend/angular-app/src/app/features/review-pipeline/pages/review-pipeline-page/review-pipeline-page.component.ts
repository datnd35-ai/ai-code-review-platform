import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';

import { LoadingComponent } from '../../../../shared/components/loading/loading.component';
import { NodeTemplate, ViewportState } from '../../models/pipeline.models';
import { ReviewPipelineService } from '../../services/review-pipeline.service';
import { NodeConfigurationPanelComponent } from '../../components/node-configuration-panel/node-configuration-panel.component';
import { NodeLibraryComponent } from '../../components/node-library/node-library.component';
import { PipelineCanvasComponent } from '../../components/pipeline-canvas/pipeline-canvas.component';
import { PipelineExecutionPanelComponent } from '../../components/pipeline-execution-panel/pipeline-execution-panel.component';
import { PipelineToolbarComponent } from '../../components/pipeline-toolbar/pipeline-toolbar.component';

@Component({
    selector: 'app-review-pipeline-page',
    standalone: true,
    imports: [
        PipelineToolbarComponent,
        PipelineCanvasComponent,
        NodeLibraryComponent,
        NodeConfigurationPanelComponent,
        PipelineExecutionPanelComponent,
        LoadingComponent,
    ],
    templateUrl: './review-pipeline-page.component.html',
    styleUrl: './review-pipeline-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReviewPipelinePageComponent {
    readonly connectingFromNodeId = signal<string | null>(null);

    readonly nodeCount = computed(() => this.pipelineService.nodes().length);
    readonly aiNodeCount = computed(() => this.pipelineService.nodes().filter((node) => node.category === 'AI').length);
    readonly connectionCount = computed(() => this.pipelineService.edges().length);
    readonly completedNodeCount = computed(() => Object.values(this.pipelineService.executionState().nodeResults)
        .filter((result) => result.status === 'success').length);

    readonly statusLabel = computed(() => {
        switch (this.pipelineService.pipelineStatus()) {
            case 'running':
                return 'Running';
            case 'success':
                return 'Success';
            case 'failed':
                return 'Failed';
            default:
                return 'Ready';
        }
    });

    constructor(private readonly reviewPipelineService: ReviewPipelineService) { }

    get pipelineService(): ReviewPipelineService {
        return this.reviewPipelineService;
    }

    savePipeline(): void {
        this.pipelineService.savePipeline();
    }

    runPipeline(): void {
        this.pipelineService.executePipeline();
    }

    openNodeLibrary(): void {
        this.pipelineService.setNodeLibraryOpen(true);
    }

    closeNodeLibrary(): void {
        this.pipelineService.setNodeLibraryOpen(false);
    }

    addNode(template: NodeTemplate): void {
        this.pipelineService.addNodeFromTemplate(template);
        this.closeNodeLibrary();
    }

    selectNode(nodeId: string | null): void {
        this.pipelineService.selectNode(nodeId);
    }

    removeNode(nodeId: string): void {
        this.pipelineService.deleteNode(nodeId);

        if (this.connectingFromNodeId() === nodeId) {
            this.connectingFromNodeId.set(null);
        }
    }

    startConnection(sourceNodeId: string): void {
        this.connectingFromNodeId.set(sourceNodeId);
    }

    completeConnection(targetNodeId: string): void {
        const sourceNodeId = this.connectingFromNodeId();
        if (!sourceNodeId) {
            return;
        }

        this.pipelineService.connectNodes(sourceNodeId, targetNodeId);
        this.connectingFromNodeId.set(null);
    }

    cancelConnection(): void {
        this.connectingFromNodeId.set(null);
    }

    moveNode(event: { nodeId: string; x: number; y: number }): void {
        this.pipelineService.moveNode(event.nodeId, event.x, event.y);
    }

    updateSelectedNodeConfig(configPatch: Record<string, unknown>): void {
        const selectedNode = this.pipelineService.selectedNode();
        if (!selectedNode) {
            return;
        }

        this.pipelineService.updateNodeConfig(selectedNode.id, configPatch);
    }

    updateViewport(viewport: ViewportState): void {
        this.pipelineService.updateViewport(viewport);
    }

    onKeydown(event: KeyboardEvent): void {
        const selectedNode = this.pipelineService.selectedNode();
        if (!selectedNode) {
            return;
        }

        const target = event.target as HTMLElement;
        if (target.closest('input, textarea, select')) {
            return;
        }

        if (event.key === 'Delete' || event.key === 'Backspace') {
            this.removeNode(selectedNode.id);
            event.preventDefault();
        }

        if (event.key === 'Escape') {
            this.cancelConnection();
            this.selectNode(null);
        }
    }

    openExecutionHistory(): void {
        this.pipelineService.setExecutionTab('overview');
    }
}
