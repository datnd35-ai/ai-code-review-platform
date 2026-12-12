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
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Dependency Graph',
            description: 'Dependency graph panel đang chờ backend graph API.',
        },
    },
    {
        path: 'knowledge-memory',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Knowledge & Memory',
            description: 'Repository memory và review memory sẽ xuất hiện ở màn này.',
        },
    },
    {
        path: 'tools-rules',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Tools & Rules',
            description: 'Tool registry và validation rules dashboard đang được chuẩn bị.',
        },
    },
    {
        path: 'traces-logs',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Traces & Logs',
            description: 'Observability traces sẽ được đồng bộ từ backend telemetry service.',
        },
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
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Evaluations',
            description: 'Evaluation runs chưa có endpoint public ở phase hiện tại.',
        },
    },
    {
        path: 'model-arena',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Model Arena',
            description: 'Model arena UI sẵn sàng, đang chờ kết nối benchmark backend.',
        },
    },
    {
        path: 'models',
        loadComponent: () =>
            import('./shared/pages/coming-soon-page.component').then((component) => component.ComingSoonPageComponent),
        data: {
            title: 'Models',
            description: 'Model provider setup panel sẽ được mở rộng ở phase setup.',
        },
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
