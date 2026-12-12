import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

type IntegrationStatus = 'installed' | 'not_installed';

interface IntegrationConnection {
    name: string;
}

interface IntegrationItem {
    key: string;
    name: string;
    status: IntegrationStatus;
    logo: string;
    connections?: IntegrationConnection[];
}

@Component({
    selector: 'app-connections-page',
    standalone: true,
    templateUrl: './connections-page.component.html',
    styleUrl: './connections-page.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ConnectionsPageComponent {
    private readonly router = inject(Router);

    readonly integrations: IntegrationItem[] = [
        {
            key: 'github-enterprise',
            name: 'GitHub Enterprise',
            status: 'installed',
            logo: 'GH',
            connections: [{ name: 'sentry-test' }],
        },
        {
            key: 'bitbucket',
            name: 'Bitbucket',
            status: 'not_installed',
            logo: 'BB',
        },
        {
            key: 'github',
            name: 'GitHub',
            status: 'not_installed',
            logo: 'GH',
        },
        {
            key: 'jira',
            name: 'Jira',
            status: 'not_installed',
            logo: 'J',
        },
        {
            key: 'slack',
            name: 'Slack',
            status: 'not_installed',
            logo: 'S',
        },
        {
            key: 'azure-devops',
            name: 'Azure DevOps',
            status: 'not_installed',
            logo: 'AZ',
        },
    ];

    readonly message = signal('');

    install(integration: IntegrationItem): void {
        if (this.isGithubIntegration(integration)) {
            this.openGithubImport(integration);
            return;
        }

        this.message.set(`Install flow for ${integration.name} will be connected in the next phase.`);
    }

    addAnother(integration: IntegrationItem): void {
        if (this.isGithubIntegration(integration)) {
            this.openGithubImport(integration);
            return;
        }

        this.message.set(`Add another account for ${integration.name} is ready for backend wiring.`);
    }

    configure(integration: IntegrationItem, connectionName: string): void {
        if (this.isGithubIntegration(integration)) {
            this.openGithubImport(integration);
            return;
        }

        this.message.set(`Configure ${connectionName} (${integration.name}) is ready for backend wiring.`);
    }

    remove(integration: IntegrationItem, connectionName: string): void {
        this.message.set(`Remove ${connectionName} from ${integration.name} is ready for backend wiring.`);
    }

    openIntegration(integration: IntegrationItem): void {
        if (this.isGithubIntegration(integration)) {
            this.openGithubImport(integration);
        }
    }

    private isGithubIntegration(integration: IntegrationItem): boolean {
        return integration.key.includes('github');
    }

    private openGithubImport(integration: IntegrationItem): void {
        void this.router.navigate(['/connections/github-import', integration.key], {
            queryParams: {
                name: integration.name,
            },
        });
    }
}
