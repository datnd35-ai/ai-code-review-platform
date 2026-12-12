import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';

import { PipelineNode } from '../../models/pipeline.models';

@Component({
    selector: 'app-pipeline-node',
    standalone: true,
    templateUrl: './pipeline-node.component.html',
    styleUrl: './pipeline-node.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PipelineNodeComponent {
    @Input({ required: true }) node!: PipelineNode;
    @Input() selected = false;

    @Output() readonly nodeSelect = new EventEmitter<string>();
    @Output() readonly nodeDelete = new EventEmitter<string>();
    @Output() readonly startConnection = new EventEmitter<string>();
    @Output() readonly completeConnection = new EventEmitter<string>();
    @Output() readonly dragStart = new EventEmitter<PointerEvent>();

    onSelect(): void {
        this.nodeSelect.emit(this.node.id);
    }

    onDelete(event: MouseEvent): void {
        event.stopPropagation();
        this.nodeDelete.emit(this.node.id);
    }

    onStartConnection(event: MouseEvent): void {
        event.stopPropagation();
        this.startConnection.emit(this.node.id);
    }

    onCompleteConnection(event: MouseEvent): void {
        event.stopPropagation();
        this.completeConnection.emit(this.node.id);
    }

    onDragStart(event: PointerEvent): void {
        event.stopPropagation();
        this.dragStart.emit(event);
    }

    trackByCategory(category: string): string {
        return category;
    }
}
