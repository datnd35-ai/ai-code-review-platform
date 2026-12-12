import { Injectable, computed, signal } from '@angular/core';

import { DEFAULT_WORKFLOW_EDGES, DEFAULT_WORKFLOW_NODES, NODE_LIBRARY } from '../mock/pipeline-node-library';
import {
    ExecutionPanelTab,
    ExecutionRunSummary,
    NodeExecutionResult,
    NodeTemplate,
    PipelineEdge,
    PipelineExecutionState,
    PipelineNode,
    PipelineNodeType,
    PipelineSnapshot,
    ViewportState,
} from '../models/pipeline.models';

const STORAGE_KEY = 'ai-code-review.review-pipeline.v1';

@Injectable({ providedIn: 'root' })
export class ReviewPipelineService {
    readonly loading = signal<boolean>(true);

    readonly nodes = signal<PipelineNode[]>(structuredClone(DEFAULT_WORKFLOW_NODES));
    readonly edges = signal<PipelineEdge[]>(structuredClone(DEFAULT_WORKFLOW_EDGES));
    readonly selectedNodeId = signal<string | null>(null);

    readonly viewport = signal<ViewportState>({ zoom: 0.74, panX: -20, panY: 28 });
    readonly nodeLibraryOpen = signal<boolean>(false);
    readonly executionTab = signal<ExecutionPanelTab>('logs');

    readonly executionState = signal<PipelineExecutionState>({
        status: 'idle',
        executionId: null,
        startedAt: null,
        durationMs: null,
        currentNodeId: null,
        tokenUsage: 0,
        errorMessage: null,
        logs: [
            { level: 'INFO', message: 'Pipeline ready. Waiting for execution.', timestamp: new Date().toISOString() },
        ],
        nodeResults: {},
    });

    readonly runHistory = signal<ExecutionRunSummary[]>([]);

    readonly selectedNode = computed<PipelineNode | null>(() => {
        const selectedNodeId = this.selectedNodeId();
        if (!selectedNodeId) {
            return null;
        }
        return this.nodes().find((node) => node.id === selectedNodeId) ?? null;
    });

    readonly pipelineStatus = computed<'idle' | 'running' | 'success' | 'failed'>(() => this.executionState().status);

    private readonly undoStack = signal<PipelineSnapshot[]>([]);
    private readonly redoStack = signal<PipelineSnapshot[]>([]);
    private executionTimerIds: number[] = [];

    constructor() {
        this.loadPipeline();
        window.setTimeout(() => this.loading.set(false), 350);
    }

    get nodeTemplates(): NodeTemplate[] {
        return NODE_LIBRARY;
    }

    get canUndo(): boolean {
        return this.undoStack().length > 0;
    }

    get canRedo(): boolean {
        return this.redoStack().length > 0;
    }

    selectNode(nodeId: string | null): void {
        this.selectedNodeId.set(nodeId);
    }

    setNodeLibraryOpen(open: boolean): void {
        this.nodeLibraryOpen.set(open);
    }

    setExecutionTab(tab: ExecutionPanelTab): void {
        this.executionTab.set(tab);
    }

    updateViewport(partial: Partial<ViewportState>): void {
        this.viewport.update((viewport) => ({ ...viewport, ...partial }));
    }

    zoomIn(): void {
        this.viewport.update((viewport) => ({ ...viewport, zoom: Math.min(1.6, viewport.zoom + 0.1) }));
    }

    zoomOut(): void {
        this.viewport.update((viewport) => ({ ...viewport, zoom: Math.max(0.35, viewport.zoom - 0.1) }));
    }

    fitView(): void {
        this.viewport.set({ zoom: 0.74, panX: -20, panY: 28 });
    }

    autoLayout(): void {
        this.captureSnapshot();
        this.nodes.update((nodes) =>
            nodes.map((node, index) => ({
                ...node,
                x: 80 + index * 250,
                y: 120 + (index % 2 === 0 ? 0 : 120),
            })),
        );
    }

    addNodeFromTemplate(template: NodeTemplate): void {
        this.captureSnapshot();
        const newNodeId = `node-${Date.now()}`;
        const lastNode = this.nodes()[this.nodes().length - 1];
        const x = lastNode ? lastNode.x + 260 : 100;
        const y = lastNode ? lastNode.y : 120;

        this.nodes.update((nodes) => [
            ...nodes,
            {
                id: newNodeId,
                type: template.type,
                category: template.category,
                name: template.name,
                description: template.description,
                x,
                y,
                status: 'idle',
                config: structuredClone(template.defaultConfig),
            },
        ]);

        this.selectedNodeId.set(newNodeId);
    }

    deleteNode(nodeId: string): void {
        this.captureSnapshot();
        this.nodes.update((nodes) => nodes.filter((node) => node.id !== nodeId));
        this.edges.update((edges) => edges.filter((edge) => edge.sourceId !== nodeId && edge.targetId !== nodeId));

        if (this.selectedNodeId() === nodeId) {
            this.selectedNodeId.set(null);
        }
    }

    moveNode(nodeId: string, x: number, y: number): void {
        this.nodes.update((nodes) =>
            nodes.map((node) =>
                node.id === nodeId
                    ? {
                        ...node,
                        x: Math.max(0, x),
                        y: Math.max(32, y),
                    }
                    : node,
            ),
        );
    }

    connectNodes(sourceId: string, targetId: string): void {
        if (sourceId === targetId) {
            return;
        }

        const existingEdge = this.edges().some((edge) => edge.sourceId === sourceId && edge.targetId === targetId);
        if (existingEdge) {
            return;
        }

        this.captureSnapshot();
        this.edges.update((edges) => [
            ...edges,
            {
                id: `edge-${Date.now()}`,
                sourceId,
                targetId,
            },
        ]);
    }

    updateNodeConfig(nodeId: string, configPatch: Record<string, unknown>): void {
        this.captureSnapshot();
        this.nodes.update((nodes) =>
            nodes.map((node) =>
                node.id === nodeId
                    ? {
                        ...node,
                        config: {
                            ...node.config,
                            ...configPatch,
                        },
                    }
                    : node,
            ),
        );
    }

    updateNodeStatus(nodeId: string, status: PipelineNode['status']): void {
        this.nodes.update((nodes) => nodes.map((node) => (node.id === nodeId ? { ...node, status } : node)));
    }

    resetNodeStatuses(): void {
        this.nodes.update((nodes) => nodes.map((node) => ({ ...node, status: 'idle' })));
    }

    undo(): void {
        const stack = this.undoStack();
        if (stack.length === 0) {
            return;
        }

        const current = this.createSnapshot();
        const previous = stack[stack.length - 1];

        this.redoStack.update((redo) => [...redo, current]);
        this.undoStack.set(stack.slice(0, -1));
        this.restoreSnapshot(previous);
    }

    redo(): void {
        const stack = this.redoStack();
        if (stack.length === 0) {
            return;
        }

        const current = this.createSnapshot();
        const next = stack[stack.length - 1];

        this.undoStack.update((undo) => [...undo, current]);
        this.redoStack.set(stack.slice(0, -1));
        this.restoreSnapshot(next);
    }

    savePipeline(): void {
        const snapshot = this.createSnapshot();
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(snapshot));
        this.appendLog('SUCCESS', 'Pipeline state saved locally.');
    }

    loadPipeline(): void {
        const raw = window.localStorage.getItem(STORAGE_KEY);
        if (!raw) {
            return;
        }

        try {
            const parsed = JSON.parse(raw) as PipelineSnapshot;
            if (!parsed.nodes || !parsed.edges) {
                return;
            }
            this.restoreSnapshot(parsed);
            this.appendLog('INFO', 'Loaded pipeline from local storage.');
        } catch {
            this.appendLog('WARN', 'Could not load saved pipeline. Using defaults.');
        }
    }

    executePipeline(): void {
        if (this.executionState().status === 'running') {
            return;
        }

        if (this.nodes().length === 0) {
            this.executionState.update((state) => ({
                ...state,
                status: 'failed',
                errorMessage: 'Pipeline has no nodes. Add at least one node before running.',
                executionId: `exec-${Date.now()}`,
                durationMs: 0,
                startedAt: new Date().toISOString(),
            }));
            this.appendLog('ERROR', 'Execution failed: no nodes found.');
            return;
        }

        this.clearExecutionTimers();
        this.resetNodeStatuses();

        const startedAt = Date.now();
        const executionId = `exec-${startedAt}`;

        this.executionState.set({
            status: 'running',
            executionId,
            startedAt: new Date(startedAt).toISOString(),
            durationMs: null,
            currentNodeId: null,
            tokenUsage: 0,
            errorMessage: null,
            logs: [
                {
                    level: 'INFO',
                    message: `Execution ${executionId} started.`,
                    timestamp: new Date().toISOString(),
                },
            ],
            nodeResults: {},
        });

        const orderedNodes = this.resolveExecutionOrder();

        let elapsedOffset = 0;
        orderedNodes.forEach((node, index) => {
            const runDelay = elapsedOffset;
            const runDuration = 520 + (index % 3) * 120;
            elapsedOffset += runDuration;

            const runningTimer = window.setTimeout(() => {
                this.updateNodeStatus(node.id, 'running');
                this.executionState.update((state) => ({ ...state, currentNodeId: node.id }));
                this.appendLog('INFO', `[${node.name}] execution started.`);
            }, runDelay);

            const completeTimer = window.setTimeout(() => {
                const tokens = node.type.startsWith('ai_') ? 320 + index * 28 : 64 + index * 6;

                this.updateNodeStatus(node.id, 'success');
                this.executionState.update((state) => ({
                    ...state,
                    tokenUsage: state.tokenUsage + tokens,
                    nodeResults: {
                        ...state.nodeResults,
                        [node.id]: this.createNodeResult(node.id, node.name, runDuration, tokens),
                    },
                }));

                this.appendLog('SUCCESS', `[${node.name}] completed successfully.`);
            }, runDelay + runDuration);

            this.executionTimerIds.push(runningTimer, completeTimer);
        });

        const finalizeTimer = window.setTimeout(() => {
            const durationMs = Date.now() - startedAt;
            this.executionState.update((state) => ({
                ...state,
                status: 'success',
                currentNodeId: null,
                durationMs,
            }));

            this.appendLog('SUCCESS', `Execution finished in ${(durationMs / 1000).toFixed(2)}s.`);
            this.runHistory.update((history) => [
                {
                    id: executionId,
                    startedAt: new Date(startedAt).toISOString(),
                    durationMs,
                    status: 'success' as const,
                },
                ...history,
            ].slice(0, 10));
        }, elapsedOffset + 70);

        this.executionTimerIds.push(finalizeTimer);
    }

    private createNodeResult(
        nodeId: string,
        nodeName: string,
        durationMs: number,
        tokenUsage: number,
    ): NodeExecutionResult {
        return {
            nodeId,
            nodeName,
            status: 'success',
            durationMs,
            tokenUsage,
            summary: `${nodeName} processed successfully.`,
        };
    }

    private resolveExecutionOrder(): PipelineNode[] {
        const nodes = this.nodes();
        const edges = this.edges();

        const incomingCount = new Map<string, number>();
        const adjacency = new Map<string, string[]>();

        nodes.forEach((node) => {
            incomingCount.set(node.id, 0);
            adjacency.set(node.id, []);
        });

        edges.forEach((edge) => {
            adjacency.get(edge.sourceId)?.push(edge.targetId);
            incomingCount.set(edge.targetId, (incomingCount.get(edge.targetId) ?? 0) + 1);
        });

        const queue = nodes
            .filter((node) => (incomingCount.get(node.id) ?? 0) === 0)
            .sort((a, b) => a.x - b.x)
            .map((node) => node.id);

        const sortedIds: string[] = [];

        while (queue.length > 0) {
            const nodeId = queue.shift();
            if (!nodeId) {
                break;
            }
            sortedIds.push(nodeId);

            const neighbors = adjacency.get(nodeId) ?? [];
            neighbors.forEach((neighborId) => {
                const nextCount = (incomingCount.get(neighborId) ?? 0) - 1;
                incomingCount.set(neighborId, nextCount);
                if (nextCount === 0) {
                    queue.push(neighborId);
                }
            });
        }

        if (sortedIds.length !== nodes.length) {
            return [...nodes].sort((a, b) => a.x - b.x);
        }

        const sortedNodeMap = new Map(nodes.map((node) => [node.id, node]));
        return sortedIds.map((id) => sortedNodeMap.get(id)).filter((node): node is PipelineNode => Boolean(node));
    }

    private appendLog(level: 'INFO' | 'SUCCESS' | 'WARN' | 'ERROR', message: string): void {
        this.executionState.update((state) => ({
            ...state,
            logs: [...state.logs, { level, message, timestamp: new Date().toISOString() }],
        }));
    }

    private createSnapshot(): PipelineSnapshot {
        return {
            nodes: structuredClone(this.nodes()),
            edges: structuredClone(this.edges()),
            selectedNodeId: this.selectedNodeId(),
        };
    }

    private captureSnapshot(): void {
        this.undoStack.update((stack) => [...stack, this.createSnapshot()].slice(-50));
        this.redoStack.set([]);
    }

    private restoreSnapshot(snapshot: PipelineSnapshot): void {
        this.nodes.set(structuredClone(snapshot.nodes));
        this.edges.set(structuredClone(snapshot.edges));
        this.selectedNodeId.set(snapshot.selectedNodeId);
    }

    private clearExecutionTimers(): void {
        this.executionTimerIds.forEach((timerId) => window.clearTimeout(timerId));
        this.executionTimerIds = [];
    }
}
