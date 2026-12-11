import { ChangeDetectionStrategy, Component, signal } from '@angular/core';

interface ReviewFinding {
    id: string;
    severity: 'CRITICAL' | 'WARNING' | 'SUGGESTION';
    filePath: string;
    line: string;
    title: string;
    status: 'OPEN' | 'RESOLVED';
}

@Component({
    selector: 'app-code-reviews-page',
    standalone: true,
    templateUrl: './code-reviews-page.component.html',
    styleUrl: './code-reviews-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CodeReviewsPageComponent {
    readonly findings = signal<ReviewFinding[]>([]);
}
