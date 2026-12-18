import { Routes } from '@angular/router';

export const routes: Routes = [
    {
        path: '',
        pathMatch: 'full',
        redirectTo: 'repositories',
    },
    {
        path: 'repositories',
        loadChildren: () =>
            import('./features/repositories/repositories.routes').then((module) => module.REPOSITORIES_ROUTES),
    },
    {
        path: 'dashboard',
        loadComponent: () =>
            import('./features/overview/pages/overview-page/overview-page.component').then(
                (component) => component.OverviewPageComponent,
            ),
    },
    {
        path: 'pull-requests',
        loadComponent: () =>
            import('./features/pull-requests/pages/pull-requests-page/pull-requests-page.component').then(
                (component) => component.PullRequestsPageComponent,
            ),
    },
    {
        path: 'code-reviews',
        loadComponent: () =>
            import('./features/code-reviews/pages/code-reviews-page/code-reviews-page.component').then(
                (component) => component.CodeReviewsPageComponent,
            ),
    },
    {
        path: 'review-history',
        loadComponent: () =>
            import('./features/review-history/pages/review-history-page/review-history-page.component').then(
                (component) => component.ReviewHistoryPageComponent,
            ),
    },
    {
        path: 'review-pipeline',
        loadComponent: () =>
            import('./features/review-pipeline/pages/review-pipeline-page/review-pipeline-page.component').then(
                (component) => component.ReviewPipelinePageComponent,
            ),
    },
    {
        path: 'dependency-graph',
        loadComponent: () =>
            import('./features/dependency-graph/pages/dependency-graph-page/dependency-graph-page.component').then(
                (component) => component.DependencyGraphPageComponent,
            ),
    },
    {
        path: 'knowledge-memory',
        loadComponent: () =>
            import('./features/knowledge-memory/pages/knowledge-memory-page/knowledge-memory-page.component').then(
                (component) => component.KnowledgeMemoryPageComponent,
            ),
    },
    {
        path: 'tools-rules',
        loadComponent: () =>
            import('./features/tools-rules/pages/tools-rules-page/tools-rules-page.component').then(
                (component) => component.ToolsRulesPageComponent,
            ),
    },
    {
        path: 'traces-logs',
        loadComponent: () =>
            import('./features/traces-logs/pages/traces-logs-page/traces-logs-page.component').then(
                (component) => component.TracesLogsPageComponent,
            ),
    },
    {
        path: 'usage-cost',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Usage & Cost',
            description: 'Token usage và cost analytics sẽ hiển thị sau khi có billing metrics API.',
        },
    },
    {
        path: 'evaluations',
        loadComponent: () =>
            import('./features/evaluations/pages/evaluations-page/evaluations-page.component').then((component) => component.EvaluationsPageComponent),
        data: {
            title: 'Evaluations',
            description: 'Evaluation runs chưa có endpoint public ở phase hiện tại.',
        },
    },
    {
        path: 'model-arena',
        loadComponent: () =>
            import('./features/model-arena/pages/model-arena-page/model-arena-page.component').then(
                (component) => component.ModelArenaPageComponent,
            ),
    },
    {
        path: 'models',
        loadComponent: () =>
            import('./features/models/pages/models-page/models-page.component').then(
                (component) => component.ModelsPageComponent,
            ),
    },
    {
        path: 'connections',
        loadComponent: () =>
            import('./features/connections/pages/connections-page/connections-page.component').then(
                (component) => component.ConnectionsPageComponent,
            ),
    },
    {
        path: 'connections/github-import/:provider',
        loadComponent: () =>
            import('./features/connections/pages/github-import-page/github-import-page.component').then(
                (component) => component.GithubImportPageComponent,
            ),
    },
    {
        path: 'settings',
        loadComponent: () =>
            import('./features/settings/pages/settings-page/settings-page.component').then(
                (component) => component.SettingsPageComponent,
            ),
    },
    {
        path: '**',
        redirectTo: 'repositories',
    },
];
