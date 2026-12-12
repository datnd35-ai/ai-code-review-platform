import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { LoadingComponent } from '../../../../shared/components/loading/loading.component';

type GithubWizardStep = 1 | 2 | 3;

interface LabelMappingRow {
    label: string;
    target: string;
}

interface GithubOrganization {
    login: string;
}

interface GithubRepository {
    full_name: string;
}

interface GithubImportOptionsPayload {
    personal_access_token: string;
    provider: string;
    integrationName: string;
    github_api_url: string;
    organization: string | null;
    parentProject: string | null;
    importAllRepositories: boolean;
    repositories: string[];
    issueImportOption: {
        publicRoles: string[];
        importIssues: boolean;
        closedIssueState: string | null;
        assigneesIssueField: string | null;
        issueLabelMappings: Array<{
            gitHubIssueLabel: string;
            oneDevIssueField: string;
        }>;
    };
}

interface GithubImportOptionsSaveResponse {
    account_username: string;
    provider_account_id: string;
    integration_name: string;
    organization: string | null;
    parent_project: string | null;
    import_all_repositories: boolean;
    repositories_count: number;
    import_issues: boolean;
    issue_label_mappings_count: number;
}

@Component({
    selector: 'app-github-import-page',
    standalone: true,
    imports: [LoadingComponent],
    templateUrl: './github-import-page.component.html',
    styleUrl: './github-import-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class GithubImportPageComponent {
    private readonly defaultGithubIssueLabels = [
        'bug',
        'documentation',
        'duplicate',
        'enhancement',
        'good first issue',
        'help wanted',
        'invalid',
        'question',
    ] as const;

    private readonly route = inject(ActivatedRoute);
    private readonly router = inject(Router);

    readonly provider = signal(this.route.snapshot.paramMap.get('provider') ?? 'github');
    readonly integrationName = signal(this.route.snapshot.queryParamMap.get('name') ?? 'GitHub');

    readonly activeStep = signal<GithubWizardStep>(1);
    readonly maxUnlockedStep = signal<GithubWizardStep>(1);

    readonly githubApiUrl = signal('https://api.github.com');
    readonly githubPersonalAccessToken = signal('');
    readonly step1ApiUrlError = signal('');
    readonly step1TokenError = signal('');

    readonly selectedOrganization = signal('');
    readonly selectedParentProject = signal('');
    readonly selectedRepository = signal('');
    readonly step2RepositoryError = signal('');
    readonly step2LoadError = signal('');

    readonly importAllRepositories = signal(false);
    readonly importIssues = signal(true);
    readonly publicRoles = signal('');
    readonly selectedClosedIssueState = signal('');
    readonly selectedAssigneeField = signal('');
    readonly infoMessage = signal('');
    readonly isCheckingToken = signal(false);
    readonly isSavingOptions = signal(false);
    readonly isLoadingStep2Data = signal(false);
    readonly isLoadingRepositories = signal(false);
    readonly step3ClosedIssueStateError = signal('');
    readonly step3AssigneeFieldError = signal('');
    readonly step3LabelMappingError = signal('');

    readonly githubOrganizations = signal<string[]>([]);
    readonly availableRepositories = signal<string[]>([]);
    readonly parentProjects = ['AI Code Review Platform', 'Backend Services', 'Frontend Apps'];
    readonly issueStates = ['Done', 'Closed', 'Resolved'];
    readonly assigneeFields = ['Assignees', 'Owner', 'Reviewer'];
    readonly oneDevIssueFields = [
        'Type::Enhancement',
        'Type::Bug',
        'Type::Task',
        'Type::Support Request',
        'Type::Build Failed',
        'Priority::Minor',
        'Priority::Normal',
    ];

    readonly pageTitle = computed(() => `${this.integrationName()} import setup`);
    readonly canAccessStep2 = computed(() => this.maxUnlockedStep() >= 2);
    readonly canAccessStep3 = computed(() => this.maxUnlockedStep() >= 3);

    readonly labelMappings = signal<LabelMappingRow[]>(this.createDefaultLabelMappings());

    goToStep(step: GithubWizardStep): void {
        if (step > this.maxUnlockedStep()) {
            this.infoMessage.set('Please complete previous steps before continuing.');
            return;
        }

        this.activeStep.set(step);
    }

    async nextStep(): Promise<void> {
        const currentStep = this.activeStep();

        if (currentStep === 1 && !this.validateStep1()) {
            return;
        }

        if (currentStep === 1) {
            const isTokenValid = await this.verifyGithubToken();
            if (!isTokenValid) {
                return;
            }

            const isStep2DataLoaded = await this.loadStep2Data();
            if (!isStep2DataLoaded) {
                return;
            }
        }

        if (currentStep === 2 && !this.validateStep2()) {
            return;
        }

        if (currentStep === 1) {
            this.maxUnlockedStep.set(2);
        }

        if (currentStep === 2) {
            this.maxUnlockedStep.set(3);
        }

        if (currentStep < 3) {
            this.activeStep.set((currentStep + 1) as GithubWizardStep);
            this.infoMessage.set('');
        }
    }

    previousStep(): void {
        const currentStep = this.activeStep();
        if (currentStep > 1) {
            this.activeStep.set((currentStep - 1) as GithubWizardStep);
        }
    }

    updateLabelMapping(index: number, target: string): void {
        this.labelMappings.update((rows) => rows.map((row, i) => (i === index ? { ...row, target } : row)));
        if (this.step3LabelMappingError()) {
            this.step3LabelMappingError.set('');
        }
    }

    clearLabelMapping(index: number): void {
        this.labelMappings.update((rows) => rows.filter((_, i) => i !== index));
        if (this.step3LabelMappingError()) {
            this.step3LabelMappingError.set('');
        }
    }

    resetDefaultLabelMappings(): void {
        this.labelMappings.set(this.createDefaultLabelMappings());
        this.step3LabelMappingError.set('');
    }

    onApiUrlInput(value: string): void {
        this.githubApiUrl.set(value);
        if (this.step1ApiUrlError()) {
            this.step1ApiUrlError.set('');
        }
    }

    onTokenInput(value: string): void {
        this.githubPersonalAccessToken.set(value);
        if (this.step1TokenError()) {
            this.step1TokenError.set('');
        }
        if (this.infoMessage()) {
            this.infoMessage.set('');
        }
    }

    onRepositorySelection(value: string): void {
        this.selectedRepository.set(value);
        if (this.step2RepositoryError()) {
            this.step2RepositoryError.set('');
        }
    }

    async onOrganizationChange(value: string): Promise<void> {
        this.selectedOrganization.set(value);
        this.selectedRepository.set('');
        this.step2RepositoryError.set('');

        const isLoaded = await this.loadRepositoriesForSelectedOrganization();
        if (!isLoaded && !this.step2LoadError()) {
            this.step2LoadError.set('Failed to load repositories for selected organization.');
        }
    }

    onToggleImportAllRepositories(): void {
        const nextValue = !this.importAllRepositories();
        this.importAllRepositories.set(nextValue);

        if (nextValue) {
            this.step2RepositoryError.set('');
        }
    }

    onPublicRolesInput(value: string): void {
        this.publicRoles.set(value);
    }

    onImportIssuesToggle(): void {
        const nextValue = !this.importIssues();
        this.importIssues.set(nextValue);

        if (!nextValue) {
            this.step3ClosedIssueStateError.set('');
            this.step3AssigneeFieldError.set('');
            this.step3LabelMappingError.set('');
        }
    }

    onClosedIssueStateChange(value: string): void {
        this.selectedClosedIssueState.set(value);
        if (this.step3ClosedIssueStateError()) {
            this.step3ClosedIssueStateError.set('');
        }
    }

    onAssigneeFieldChange(value: string): void {
        this.selectedAssigneeField.set(value);
        if (this.step3AssigneeFieldError()) {
            this.step3AssigneeFieldError.set('');
        }
    }

    backToConnections(): void {
        void this.router.navigate(['/connections']);
    }

    async saveOptions(): Promise<void> {
        if (!this.validateStep3()) {
            return;
        }

        const payload = this.buildImportOptionsPayload();
        this.isSavingOptions.set(true);
        this.infoMessage.set('Saving GitHub import options...');

        try {
            const response = await this.saveImportOptionsToBackend(payload);
            this.infoMessage.set(
                `${this.integrationName()} import options saved: ${response.repositories_count} repo scope, ${response.issue_label_mappings_count} label mappings, parent project ${response.parent_project ?? 'Uncategorized'}.`,
            );
        } catch {
            this.infoMessage.set('Failed to save import options to backend. Please verify backend API availability and try again.');
        } finally {
            this.isSavingOptions.set(false);
        }
    }

    private validateStep1(): boolean {
        const apiUrl = this.githubApiUrl().trim();
        const token = this.githubPersonalAccessToken().trim();

        let isValid = true;

        if (!apiUrl) {
            this.step1ApiUrlError.set('GitHub API URL is required.');
            isValid = false;
        } else if (!this.isValidHttpUrl(apiUrl)) {
            this.step1ApiUrlError.set('Please enter a valid http/https GitHub API URL.');
            isValid = false;
        } else {
            this.step1ApiUrlError.set('');
        }

        if (!token) {
            this.step1TokenError.set('GitHub Personal Access Token is required.');
            isValid = false;
        } else if (token.length < 20) {
            this.step1TokenError.set('Personal Access Token looks too short.');
            isValid = false;
        } else {
            this.step1TokenError.set('');
        }

        if (!isValid) {
            this.infoMessage.set('Please fix validation errors in Step 1 before continuing.');
        }

        return isValid;
    }

    private validateStep2(): boolean {
        if (this.step2LoadError()) {
            this.infoMessage.set('Step 2 failed: unable to load repositories from GitHub.');
            return false;
        }

        if (this.importAllRepositories()) {
            this.step2RepositoryError.set('');
            return true;
        }

        if (!this.selectedRepository().trim()) {
            this.step2RepositoryError.set('Please select at least one repository to import.');
            this.infoMessage.set('Please complete repository selection in Step 2 before continuing.');
            return false;
        }

        this.step2RepositoryError.set('');
        return true;
    }

    private validateStep3(): boolean {
        if (!this.importIssues()) {
            this.step3ClosedIssueStateError.set('');
            this.step3AssigneeFieldError.set('');
            this.step3LabelMappingError.set('');
            return true;
        }

        let isValid = true;

        if (!this.selectedClosedIssueState().trim()) {
            this.step3ClosedIssueStateError.set('Please choose a closed issue state for OneDev issue mapping.');
            isValid = false;
        } else {
            this.step3ClosedIssueStateError.set('');
        }

        if (!this.selectedAssigneeField().trim()) {
            this.step3AssigneeFieldError.set('Please choose an assignees issue field.');
            isValid = false;
        } else {
            this.step3AssigneeFieldError.set('');
        }

        if (!this.hasValidIssueLabelMappings()) {
            this.step3LabelMappingError.set(
                'Please keep at least one issue label mapping row and map at least one GitHub label to a OneDev issue field.',
            );
            isValid = false;
        } else {
            this.step3LabelMappingError.set('');
        }

        if (!isValid) {
            this.infoMessage.set('Please complete required OneDev import rules in Step 3 before saving.');
        }

        return isValid;
    }

    private hasValidIssueLabelMappings(): boolean {
        const rows = this.labelMappings();
        if (rows.length === 0) {
            return false;
        }

        return rows.some((row) => row.target.trim());
    }

    private createDefaultLabelMappings(): LabelMappingRow[] {
        return this.defaultGithubIssueLabels.map((label) => ({ label, target: '' }));
    }

    private buildImportOptionsPayload(): GithubImportOptionsPayload {
        const selectedRepository = this.selectedRepository().trim();
        const repositories = this.importAllRepositories()
            ? this.availableRepositories()
            : selectedRepository
                ? [selectedRepository]
                : [];

        return {
            personal_access_token: this.githubPersonalAccessToken().trim(),
            provider: this.provider(),
            integrationName: this.integrationName(),
            github_api_url: this.githubApiUrl().trim(),
            organization: this.selectedOrganization().trim() || null,
            parentProject: this.selectedParentProject().trim() || null,
            importAllRepositories: this.importAllRepositories(),
            repositories,
            issueImportOption: {
                publicRoles: this.publicRoles()
                    .split(',')
                    .map((role) => role.trim())
                    .filter(Boolean),
                importIssues: this.importIssues(),
                closedIssueState: this.importIssues() ? this.selectedClosedIssueState().trim() || null : null,
                assigneesIssueField: this.importIssues() ? this.selectedAssigneeField().trim() || null : null,
                issueLabelMappings: this.labelMappings()
                    .filter((row) => row.target.trim())
                    .map((row) => ({
                        gitHubIssueLabel: row.label,
                        oneDevIssueField: row.target,
                    })),
            },
        };
    }

    private async saveImportOptionsToBackend(
        payload: GithubImportOptionsPayload,
    ): Promise<GithubImportOptionsSaveResponse> {
        const backendApiUrl = this.resolveBackendApiUrl('/api/v1/github/import-options');
        const response = await fetch(backendApiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(`Backend save failed with status ${response.status}`);
        }

        return (await response.json()) as GithubImportOptionsSaveResponse;
    }

    private resolveBackendApiUrl(path: string): string {
        const normalizedPath = path.startsWith('/') ? path : `/${path}`;

        if (typeof window !== 'undefined' && window.location.port === '4200') {
            const protocol = window.location.protocol;
            const hostname = window.location.hostname;
            return `${protocol}//${hostname}:8000${normalizedPath}`;
        }

        return normalizedPath;
    }

    private async loadStep2Data(): Promise<boolean> {
        this.isLoadingStep2Data.set(true);
        this.step2LoadError.set('');
        this.githubOrganizations.set([]);
        this.availableRepositories.set([]);
        this.selectedOrganization.set('');
        this.selectedRepository.set('');

        try {
            const organizations = await this.fetchGithubOrganizations();
            this.githubOrganizations.set(organizations);

            const reposLoaded = await this.loadRepositoriesForSelectedOrganization();
            if (!reposLoaded) {
                return false;
            }

            return true;
        } catch {
            this.step2LoadError.set('Unable to load organizations from GitHub. Please verify API URL/token and try again.');
            this.infoMessage.set('Step 2 data load failed while fetching organizations.');
            return false;
        } finally {
            this.isLoadingStep2Data.set(false);
        }
    }

    private async loadRepositoriesForSelectedOrganization(): Promise<boolean> {
        this.isLoadingRepositories.set(true);
        this.step2LoadError.set('');

        try {
            const repositories = await this.fetchGithubRepositories(this.selectedOrganization());
            this.availableRepositories.set(repositories);

            if (repositories.length === 0) {
                this.infoMessage.set('No repositories found for the selected scope.');
            }

            return true;
        } catch {
            this.availableRepositories.set([]);
            this.step2LoadError.set('Unable to load repositories from GitHub for this account/organization.');
            this.infoMessage.set('Step 2 data load failed while fetching repositories.');
            return false;
        } finally {
            this.isLoadingRepositories.set(false);
        }
    }

    private async fetchGithubOrganizations(): Promise<string[]> {
        const response = await this.fetchGithubApi<GithubOrganization[]>('/user/orgs?per_page=100');
        return response.map((organization) => organization.login).filter(Boolean).sort((a, b) => a.localeCompare(b));
    }

    private async fetchGithubRepositories(organization: string): Promise<string[]> {
        const endpoint = organization
            ? `/orgs/${encodeURIComponent(organization)}/repos?per_page=100&sort=full_name&direction=asc`
            : '/user/repos?per_page=100&sort=full_name&direction=asc&affiliation=owner,collaborator,organization_member';

        const response = await this.fetchGithubApi<GithubRepository[]>(endpoint);
        return response.map((repository) => repository.full_name).filter(Boolean).sort((a, b) => a.localeCompare(b));
    }

    private async fetchGithubApi<T>(pathWithQuery: string): Promise<T> {
        const apiUrl = this.githubApiUrl().trim();
        const token = this.githubPersonalAccessToken().trim();
        const endpoint = this.buildApiEndpoint(apiUrl, pathWithQuery);

        if (!endpoint) {
            throw new Error('Invalid API endpoint');
        }

        const response = await fetch(endpoint, {
            method: 'GET',
            headers: {
                Accept: 'application/vnd.github+json',
                Authorization: `Bearer ${token}`,
                'X-GitHub-Api-Version': '2022-11-28',
            },
        });

        if (!response.ok) {
            throw new Error(`GitHub API error: ${response.status}`);
        }

        return (await response.json()) as T;
    }

    private async verifyGithubToken(): Promise<boolean> {
        const apiUrl = this.githubApiUrl().trim();
        const token = this.githubPersonalAccessToken().trim();

        const userApiEndpoint = this.buildUserApiEndpoint(apiUrl);
        if (!userApiEndpoint) {
            this.step1ApiUrlError.set('Unable to build GitHub user API endpoint from this URL.');
            return false;
        }

        this.isCheckingToken.set(true);
        this.infoMessage.set('Checking GitHub Personal Access Token...');

        try {
            const response = await fetch(userApiEndpoint, {
                method: 'GET',
                headers: {
                    Accept: 'application/vnd.github+json',
                    Authorization: `Bearer ${token}`,
                    'X-GitHub-Api-Version': '2022-11-28',
                },
            });

            if (!response.ok) {
                if (response.status === 401) {
                    this.step1TokenError.set('Token is invalid or expired. Please use a valid Personal Access Token.');
                } else if (response.status === 403) {
                    this.step1TokenError.set('Token is not authorized to access this API. Check token permissions and org policies.');
                } else {
                    this.step1TokenError.set(`GitHub API rejected the token (HTTP ${response.status}).`);
                }

                this.infoMessage.set('Step 1 failed: unable to authenticate with provided token.');
                return false;
            }

            const scopesHeader = response.headers.get('x-oauth-scopes');
            if (scopesHeader) {
                const scopes = scopesHeader
                    .split(',')
                    .map((scope) => scope.trim())
                    .filter(Boolean);
                const requiredScopes = ['repo', 'read:org'];
                const missingScopes = requiredScopes.filter((scope) => !scopes.includes(scope));

                if (missingScopes.length > 0) {
                    this.step1TokenError.set(
                        `Token is valid but missing required scopes: ${missingScopes.join(', ')}.`,
                    );
                    this.infoMessage.set('Step 1 failed: token does not have required scopes.');
                    return false;
                }
            }

            const payload = (await response.json()) as { login?: string };
            this.step1TokenError.set('');
            this.infoMessage.set(
                payload.login
                    ? `Authenticated as ${payload.login}. You can continue to Step 2.`
                    : 'Authentication successful. You can continue to Step 2.',
            );
            return true;
        } catch {
            this.step1TokenError.set('Could not verify token due to network/CORS issue. Please check API URL and connectivity.');
            this.infoMessage.set('Step 1 failed: network error while validating token.');
            return false;
        } finally {
            this.isCheckingToken.set(false);
        }
    }

    private buildUserApiEndpoint(apiUrl: string): string | null {
        return this.buildApiEndpoint(apiUrl, '/user');
    }

    private buildApiEndpoint(apiUrl: string, path: string): string | null {
        try {
            const normalizedBaseUrl = apiUrl.endsWith('/') ? apiUrl : `${apiUrl}/`;
            const normalizedPath = path.startsWith('/') ? path.slice(1) : path;
            return new URL(normalizedPath, normalizedBaseUrl).toString();
        } catch {
            return null;
        }
    }

    private isValidHttpUrl(value: string): boolean {
        try {
            const parsed = new URL(value);
            return parsed.protocol === 'http:' || parsed.protocol === 'https:';
        } catch {
            return false;
        }
    }
}
