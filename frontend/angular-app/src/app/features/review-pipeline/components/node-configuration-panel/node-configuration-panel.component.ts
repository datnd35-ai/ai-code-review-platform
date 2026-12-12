import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { PipelineNode } from '../../models/pipeline.models';

@Component({
    selector: 'app-node-configuration-panel',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './node-configuration-panel.component.html',
    styleUrl: './node-configuration-panel.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NodeConfigurationPanelComponent {
    @Input() node: PipelineNode | null = null;

    @Output() readonly close = new EventEmitter<void>();
    @Output() readonly removeNode = new EventEmitter<string>();
    @Output() readonly updateConfig = new EventEmitter<Record<string, unknown>>();

    readonly reviewCategories = ['Bugs', 'Security', 'Performance', 'Maintainability', 'Best Practices'];

    textConfig(key: string, fallback = ''): string {
        const value = this.node?.config[key];
        return typeof value === 'string' ? value : fallback;
    }

    numberConfig(key: string, fallback = 0): number {
        const value = this.node?.config[key];
        return typeof value === 'number' ? value : fallback;
    }

    categoriesConfig(): string[] {
        const value = this.node?.config['categories'];
        if (!Array.isArray(value)) {
            return [];
        }

        return value.filter((item): item is string => typeof item === 'string');
    }

    updateValue(key: string, value: string | number): void {
        this.updateConfig.emit({ [key]: value });
    }

    updatePatterns(rawValue: string): void {
        const list = rawValue
            .split(',')
            .map((item) => item.trim())
            .filter(Boolean);
        this.updateConfig.emit({ excludedPatterns: list });
    }

    patternsAsText(): string {
        const value = this.node?.config['excludedPatterns'];
        if (!Array.isArray(value)) {
            return '';
        }

        return value.filter((item): item is string => typeof item === 'string').join(', ');
    }

    toggleReviewCategory(category: string, enabled: boolean): void {
        const current = new Set(this.categoriesConfig());

        if (enabled) {
            current.add(category);
        } else {
            current.delete(category);
        }

        this.updateConfig.emit({ categories: Array.from(current) });
    }

    hasCategory(category: string): boolean {
        return this.categoriesConfig().includes(category);
    }
}
