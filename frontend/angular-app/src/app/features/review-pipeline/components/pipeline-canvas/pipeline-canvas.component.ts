import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output, computed, signal } from '@angular/core';

import { PipelineEdge, PipelineNode, ViewportState } from '../../models/pipeline.models';
import { PipelineNodeComponent } from '../pipeline-node/pipeline-node.component';

interface NodeDragState {
    nodeId: string;
    startClientX: number;
    startClientY: number;
    originX: number;
    originY: number;
}

interface PanState {
    startClientX: number;
    startClientY: number;
    originPanX: number;
    originPanY: number;
}

@Component({
    selector: 'app-pipeline-canvas',
    standalone: true,
    imports: [PipelineNodeComponent],
    templateUrl: './pipeline-canvas.component.html',
    styleUrl: './pipeline-canvas.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PipelineCanvasComponent {
    @Input({ required: true }) nodes: PipelineNode[] = [];
    @Input({ required: true }) edges: PipelineEdge[] = [];
    @Input({ required: true }) viewport!: ViewportState;
    @Input() selectedNodeId: string | null = null;
    @Input() connectingFromNodeId: string | null = null;

    @Output() readonly nodeSelect = new EventEmitter<string | null>();
    @Output() readonly nodeDelete = new EventEmitter<string>();
    @Output() readonly startConnection = new EventEmitter<string>();
    @Output() readonly completeConnection = new EventEmitter<string>();
    @Output() readonly nodeMove = new EventEmitter<{ nodeId: string; x: number; y: number }>();
    @Output() readonly viewportChange = new EventEmitter<ViewportState>();

    private dragState: NodeDragState | null = null;
    private panState: PanState | null = null;

    readonly worldTransform = computed(
        () => `translate(${this.viewport.panX}px, ${this.viewport.panY}px) scale(${this.viewport.zoom})`,
    );

    readonly canvasSize = computed(() => {
        if (this.nodes.length === 0) {
            return { width: 1600, height: 820 };
        }

        const maxX = Math.max(...this.nodes.map((node) => node.x + 260));
        const maxY = Math.max(...this.nodes.map((node) => node.y + 220));
        return {
            width: Math.max(1600, maxX + 220),
            height: Math.max(820, maxY + 120),
        };
    });

    readonly connectionHint = computed(() => {
        if (!this.connectingFromNodeId) {
            return '';
        }

        const source = this.nodes.find((node) => node.id === this.connectingFromNodeId);
        if (!source) {
            return '';
        }

        return `Connecting from ${source.name}. Click another node input handle to complete.`;
    });

    onSurfacePointerDown(event: PointerEvent): void {
        const target = event.target as HTMLElement;
        if (!target.classList.contains('canvas-surface')) {
            return;
        }

        this.nodeSelect.emit(null);

        this.panState = {
            startClientX: event.clientX,
            startClientY: event.clientY,
            originPanX: this.viewport.panX,
            originPanY: this.viewport.panY,
        };

        window.addEventListener('pointermove', this.onPointerMove);
        window.addEventListener('pointerup', this.onPointerUp);
    }

    onNodeDragStart(event: PointerEvent, nodeId: string): void {
        event.preventDefault();

        const node = this.nodes.find((item) => item.id === nodeId);
        if (!node) {
            return;
        }

        this.dragState = {
            nodeId,
            startClientX: event.clientX,
            startClientY: event.clientY,
            originX: node.x,
            originY: node.y,
        };

        this.nodeSelect.emit(nodeId);

        window.addEventListener('pointermove', this.onPointerMove);
        window.addEventListener('pointerup', this.onPointerUp);
    }

    buildEdgePath(edge: PipelineEdge): string {
        const source = this.nodes.find((node) => node.id === edge.sourceId);
        const target = this.nodes.find((node) => node.id === edge.targetId);

        if (!source || !target) {
            return '';
        }

        const sourceX = source.x + 220;
        const sourceY = source.y + 60;
        const targetX = target.x;
        const targetY = target.y + 60;

        const controlOffset = Math.max(80, (targetX - sourceX) * 0.4);
        const c1x = sourceX + controlOffset;
        const c2x = targetX - controlOffset;

        return `M ${sourceX} ${sourceY} C ${c1x} ${sourceY}, ${c2x} ${targetY}, ${targetX} ${targetY}`;
    }

    trackByNode(node: PipelineNode): string {
        return node.id;
    }

    trackByEdge(edge: PipelineEdge): string {
        return edge.id;
    }

    private readonly onPointerMove = (event: PointerEvent): void => {
        if (this.dragState) {
            const deltaX = (event.clientX - this.dragState.startClientX) / this.viewport.zoom;
            const deltaY = (event.clientY - this.dragState.startClientY) / this.viewport.zoom;

            this.nodeMove.emit({
                nodeId: this.dragState.nodeId,
                x: this.dragState.originX + deltaX,
                y: this.dragState.originY + deltaY,
            });
            return;
        }

        if (this.panState) {
            const deltaX = event.clientX - this.panState.startClientX;
            const deltaY = event.clientY - this.panState.startClientY;

            this.viewportChange.emit({
                zoom: this.viewport.zoom,
                panX: this.panState.originPanX + deltaX,
                panY: this.panState.originPanY + deltaY,
            });
        }
    };

    private readonly onPointerUp = (): void => {
        this.dragState = null;
        this.panState = null;
        window.removeEventListener('pointermove', this.onPointerMove);
        window.removeEventListener('pointerup', this.onPointerUp);
    };
}
