import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { AiChatDockService } from '../../../core/services/ai-chat-dock.service';

@Component({
    selector: 'app-ai-chat-dock',
    standalone: true,
    imports: [FormsModule, DatePipe],
    templateUrl: './ai-chat-dock.component.html',
    styleUrl: './ai-chat-dock.component.css',
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AiChatDockComponent {
    readonly chatService = inject(AiChatDockService);
    readonly draft = signal<string>('');

    readonly activeMessages = computed(() => this.chatService.activeConversation()?.messages ?? []);

    onSend(): void {
        this.chatService.sendMessage(this.draft());
        this.draft.set('');
    }
}
