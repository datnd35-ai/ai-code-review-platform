import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';

type GithubWizardStep = 1 | 2 | 3;

interface LabelMappingRow {
    label: string;
    target: string;
}

@Component({
    selector: 'app-github-import-page',
    standalone: true,
    templateUrl: './github-import-page.component.html',
    styleUrl: './github-import-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GithubImportPageComponent {
    private readonly route = inject(ActivatedRoute);
    private readonly router = inject(Router);

    readonly provider = signal(this.route.snapshot.paramMap.get('provider') ?? 'github');
    readonly integrationName = signal(this.route.snapshot.queryParamMap.get('name') ?? 'GitHub');

    readonly activeStep = signal<GithubWizardStep>(1);
    readonly importAllRepositories = signal(false);
    readonly importIssues = signal(true);
    readonly infoMessage = signal('');

    readonly githubOrganizations = ['datnd35-ai', 'ai-platform-team', 'core-engineering'];
    readonly parentProjects = ['AI Code Review Platform', 'Backend Services', 'Frontend Apps'];
    readonly issueStates = ['Done', 'Closed', 'Resolved'];
    readonly assigneeFields = ['Assignees', 'Owner', 'Reviewer'];
    readonly oneDevIssueFields = ['Severity', 'Component', 'Type', 'Team'];

    readonly pageTitle = computed(() => `${this.integrationName()} import setup`);

    readonly labelMappings: LabelMappingRow[] = [
        { label: 'bug', target: '' },
        { label: 'documentation', target: '' },
        { label: 'duplicate', target: '' },
        { label: 'enhancement', target: '' },
        { label: 'good first issue', target: '' },
        { label: 'help wanted', target: '' },
        { label: 'invalid', target: '' },
        { label: 'question', target: '' },
    ];

    goToStep(step: GithubWizardStep): void {
        this.activeStep.set(step);
    }

    nextStep(): void {
        const currentStep = this.activeStep();
        if (currentStep < 3) {
            this.activeStep.set((currentStep + 1) as GithubWizardStep);
        }
    }

    previousStep(): void {
        const currentStep = this.activeStep();
        if (currentStep > 1) {
            this.activeStep.set((currentStep - 1) as GithubWizardStep);
        }
    }

    updateLabelMapping(index: number, target: string): void {
        this.labelMappings[index].target = target;
    }

    backToConnections(): void {
        void this.router.navigate(['/connections']);
    }

    saveOptions(): void {
        this.infoMessage.set(`${this.integrationName()} import options saved (UI prototype). Backend wiring next phase.`);
    }
}
