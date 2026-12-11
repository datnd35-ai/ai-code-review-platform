import { Routes } from '@angular/router';

export const REPOSITORIES_ROUTES: Routes = [
    {
        path: '',
        loadComponent: () =>
            import('./pages/repositories-page/repositories-page.component').then(
                (component) => component.RepositoriesPageComponent,
            ),
    },
    {
        path: ':id',
        loadComponent: () =>
            import('./pages/repository-detail-page/repository-detail-page.component').then(
                (component) => component.RepositoryDetailPageComponent,
            ),
    },
];
