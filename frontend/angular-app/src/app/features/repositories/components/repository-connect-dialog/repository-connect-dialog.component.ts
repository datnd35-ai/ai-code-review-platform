import { ChangeDetectionStrategy, Component, EventEmitter, Input, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ConnectableRepository, GithubAccount } from '../../models/repository.model';

@Component({
    selector: 'app-repository-connect-dialog',
    standalone: true,
    imports: [FormsModule],
    templateUrl: './repository-connect-dialog.component.html',
    styleUrl: './repository-connect-dialog.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RepositoryConnectDialogComponent {
    @Input({ required: true }) accounts: GithubAccount[] = [];
    @Input({ required: true }) repositories: ConnectableRepository[] = [];

    @Output() readonly close = new EventEmitter<void>();
    @Output() readonly connect = new EventEmitter<ConnectableRepository[]>();

    readonly accountId = signal<string>('');
    readonly query = signal<string>('');
    readonly selectedIds = signal<Set<string>>(new Set<string>());

    filteredRepositories(): ConnectableRepository[] {
        const keyword = this.query().trim().toLowerCase();
        const accountId = this.accountId();

        const account = this.accounts.find((item) => item.id === accountId);
        const byAccount = account
            ? this.repositories.filter((repository) => repository.owner === account.username)
            : this.repositories;

        if (!keyword) {
            return byAccount;
        }

        return byAccount.filter(
            (repository) =>
                repository.name.toLowerCase().includes(keyword) ||
                repository.description.toLowerCase().includes(keyword) ||
                repository.fullName.toLowerCase().includes(keyword),
        );
    }

    toggleRepository(repositoryId: string, checked: boolean): void {
        const updatedSet = new Set(this.selectedIds());

        if (checked) {
            updatedSet.add(repositoryId);
        } else {
            updatedSet.delete(repositoryId);
        }

        this.selectedIds.set(updatedSet);
    }

    onRepositoryCheckboxChange(event: Event, repositoryId: string): void {
        const target = event.target as HTMLInputElement | null;
        this.toggleRepository(repositoryId, target?.checked ?? false);
    }

    submit(): void {
        const selected = this.repositories.filter((repository) => this.selectedIds().has(repository.id));
        this.connect.emit(selected);
    }
}
