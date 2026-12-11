import { Injectable, computed, signal } from '@angular/core';

export type ExecutionStepStatus = 'pending' | 'success' | 'failed';

export interface ExecutionStep {
    stage: 'GATE' | 'TOOL' | 'EXECUTION' | 'REPLY';
    label: string;
    status: ExecutionStepStatus;
    detail?: string;
}

export interface ChatMessage {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    createdAt: string;
    status?: 'loading' | 'success' | 'failed';
    steps?: ExecutionStep[];
    tokenUsage?: number;
    costUsd?: number;
}

export interface Conversation {
    id: string;
    title: string;
    createdAt: string;
    messages: ChatMessage[];
}

@Injectable({ providedIn: 'root' })
export class AiChatDockService {
    readonly availableModels = ['gpt-4.1-mini', 'gpt-4.1', 'claude-3.5-sonnet'] as const;

    readonly selectedModel = signal<string>(this.availableModels[0]);
    readonly isCollapsed = signal<boolean>(false);
    readonly sending = signal<boolean>(false);
    readonly integrationStatus = signal<'connected' | 'missing'>('missing');

    readonly conversations = signal<Conversation[]>([]);
    readonly activeConversationId = signal<string | null>(null);

    readonly activeConversation = computed<Conversation | null>(() => {
        const activeId = this.activeConversationId();
        if (!activeId) {
            return null;
        }

        return this.conversations().find((conversation: Conversation) => conversation.id === activeId) ?? null;
    });

    constructor() {
        this.startNewConversation();
    }

    toggleCollapsed(): void {
        this.isCollapsed.update((value: boolean) => !value);
    }

    startNewConversation(): void {
        const now = new Date().toISOString();
        const conversation: Conversation = {
            id: this.generateId('conv'),
            title: 'New Chat',
            createdAt: now,
            messages: [
                {
                    id: this.generateId('msg'),
                    role: 'assistant',
                    content:
                        'AI execution API chưa được kết nối trong frontend hiện tại. Bạn vẫn có thể soạn prompt và xem trạng thái thực thi tại đây.',
                    createdAt: now,
                    status: 'failed',
                    steps: [
                        { stage: 'GATE', label: 'Validate request context', status: 'success' },
                        { stage: 'TOOL', label: 'Select review tools', status: 'failed', detail: 'No API integration configured' },
                        { stage: 'EXECUTION', label: 'Run toolchain', status: 'failed' },
                        { stage: 'REPLY', label: 'Return assistant response', status: 'success' },
                    ],
                },
            ],
        };

        this.conversations.update((conversations: Conversation[]) => [conversation, ...conversations]);
        this.activeConversationId.set(conversation.id);
    }

    activateConversation(conversationId: string): void {
        this.activeConversationId.set(conversationId);
    }

    sendMessage(prompt: string): void {
        const trimmed = prompt.trim();
        if (!trimmed) {
            return;
        }

        const activeConversation = this.activeConversation();
        if (!activeConversation) {
            return;
        }

        this.sending.set(true);
        const now = new Date().toISOString();

        const userMessage: ChatMessage = {
            id: this.generateId('msg'),
            role: 'user',
            content: trimmed,
            createdAt: now,
            status: 'success',
        };

        const assistantMessage: ChatMessage = {
            id: this.generateId('msg'),
            role: 'assistant',
            content: 'Không thể thực thi AI review vì chưa có endpoint chat/review runtime trong backend hiện tại.',
            createdAt: new Date().toISOString(),
            status: 'failed',
            steps: [
                { stage: 'GATE', label: 'Validate execution gate', status: 'success' },
                {
                    stage: 'TOOL',
                    label: 'Resolve tool registry for current task',
                    status: 'failed',
                    detail: 'Missing integration endpoint',
                },
                { stage: 'EXECUTION', label: 'Execute tools', status: 'failed' },
                { stage: 'REPLY', label: 'Prepare fallback response', status: 'success' },
            ],
        };

        this.conversations.update((conversations: Conversation[]) =>
            conversations.map((conversation: Conversation) => {
                if (conversation.id !== activeConversation.id) {
                    return conversation;
                }

                const nextMessages = [...conversation.messages, userMessage, assistantMessage];
                return {
                    ...conversation,
                    title: conversation.title === 'New Chat' ? trimmed.slice(0, 40) : conversation.title,
                    messages: nextMessages,
                };
            }),
        );

        this.sending.set(false);
    }

    private generateId(prefix: string): string {
        return `${prefix}_${Math.random().toString(36).slice(2, 10)}`;
    }
}
