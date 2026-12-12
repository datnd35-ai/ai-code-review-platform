import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';

@Component({
    selector: 'app-pipeline-toolbar',
    standalone: true,
    templateUrl: './pipeline-toolbar.component.html',
    styleUrl: './pipeline-toolbar.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PipelineToolbarComponent {
    @Input() canUndo = false;
    @Input() canRedo = false;

    @Output() readonly addNode = new EventEmitter<void>();
    @Output() readonly undo = new EventEmitter<void>();
    @Output() readonly redo = new EventEmitter<void>();
    @Output() readonly zoomIn = new EventEmitter<void>();
    @Output() readonly zoomOut = new EventEmitter<void>();
    @Output() readonly fitView = new EventEmitter<void>();
    @Output() readonly autoLayout = new EventEmitter<void>();
    @Output() readonly executionHistory = new EventEmitter<void>();
}
