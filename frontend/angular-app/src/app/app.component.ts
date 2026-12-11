import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AiChatDockComponent } from './shared/components/ai-chat-dock/ai-chat-dock.component';
import { AiChatDockService } from './core/services/ai-chat-dock.service';

interface MenuItem {
    label: string;
    route: string;
    icon: string;
}

interface MenuGroup {
    group: string;
    items: MenuItem[];
}

@Component({
    selector: 'app-root',
    standalone: true,
    imports: [RouterOutlet, RouterLink, RouterLinkActive, AiChatDockComponent],
    templateUrl: './app.component.html',
    styleUrl: './app.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AppComponent {
    constructor(readonly chatDockService: AiChatDockService) { }

    readonly sidebarCollapsed = signal<boolean>(false);
    readonly sidebarDrawerOpen = signal<boolean>(false);
    readonly chatDrawerOpen = signal<boolean>(false);

    readonly menuGroups: MenuGroup[] = [
        {
            group: 'SYSTEM',
            items: [
                { label: 'Overview', route: '/dashboard', icon: '◉' },
                { label: 'Repositories', route: '/repositories', icon: '◍' },
                { label: 'Pull Requests', route: '/pull-requests', icon: '◎' },
                { label: 'Code Reviews', route: '/code-reviews', icon: '◆' },
                { label: 'Review History', route: '/review-history', icon: '◌' },
            ],
        },
        {
            group: 'AI ENGINE',
            items: [
                { label: 'Review Pipeline', route: '/review-pipeline', icon: '↳' },
                { label: 'Dependency Graph', route: '/dependency-graph', icon: '⎔' },
                { label: 'Knowledge & Memory', route: '/knowledge-memory', icon: '⦿' },
                { label: 'Tools & Rules', route: '/tools-rules', icon: '⚑' },
            ],
        },
        {
            group: 'OBSERVABILITY',
            items: [
                { label: 'Traces & Logs', route: '/traces-logs', icon: '⋯' },
                { label: 'Usage & Cost', route: '/usage-cost', icon: '$' },
                { label: 'Evaluations', route: '/evaluations', icon: '◔' },
                { label: 'Model Arena', route: '/model-arena', icon: '◈' },
            ],
        },
        {
            group: 'SETUP',
            items: [
                { label: 'Models', route: '/models', icon: '◧' },
                { label: 'Connections', route: '/connections', icon: '⧉' },
                { label: 'Settings', route: '/settings', icon: '▣' },
            ],
        },
    ];

    toggleSidebar(): void {
        this.sidebarCollapsed.update((value: boolean) => !value);
    }

    showSidebarText(): boolean {
        return !this.sidebarCollapsed() || this.sidebarDrawerOpen();
    }

    toggleSidebarDrawer(): void {
        this.sidebarDrawerOpen.update((value: boolean) => !value);
    }

    toggleChatDrawer(): void {
        if (this.chatDockService.isCollapsed()) {
            this.chatDockService.isCollapsed.set(false);
        }
        this.chatDrawerOpen.update((value: boolean) => !value);
    }

    openChatDock(): void {
        this.chatDockService.isCollapsed.set(false);
        this.chatDrawerOpen.set(false);
    }

    closeDrawers(): void {
        this.sidebarDrawerOpen.set(false);
        this.chatDrawerOpen.set(false);
    }
}
