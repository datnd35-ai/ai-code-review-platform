import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { NodeCategory, NodeTemplate } from '../../models/pipeline.models';

@Component({
    selector: 'app-node-library',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './node-library.component.html',
    styleUrl: './node-library.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NodeLibraryComponent {
    @Input({ required: true }) templates: NodeTemplate[] = [];

    @Output() readonly close = new EventEmitter<void>();
    @Output() readonly addNode = new EventEmitter<NodeTemplate>();

    readonly query = signal<string>('');

    readonly groupedTemplates = computed(() => {
        const normalizedQuery = this.query().trim().toLowerCase();
        const groups = new Map<NodeCategory, NodeTemplate[]>();

        this.templates
            .filter((template) => {
                if (!normalizedQuery) {
                    return true;
                }

                return (
                    template.name.toLowerCase().includes(normalizedQuery) ||
                    template.description.toLowerCase().includes(normalizedQuery) ||
                    template.category.toLowerCase().includes(normalizedQuery)
                );
            })
            .forEach((template) => {
                const current = groups.get(template.category) ?? [];
                groups.set(template.category, [...current, template]);
            });

        return Array.from(groups.entries()).map(([category, nodes]) => ({ category, nodes }));
    });

    trackByType(template: NodeTemplate): string {
        return template.type;
    }
}
