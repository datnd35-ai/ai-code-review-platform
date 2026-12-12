export type NodeCategory = 'Triggers' | 'Analysis' | 'AI' | 'Actions';

export type PipelineNodeType =
    | 'pull_request_trigger'
    | 'pull_request_updated'
    | 'manual_trigger'
    | 'fetch_repository_context'
    | 'diff_analyzer'
    | 'dependency_analyzer'
    | 'security_scanner'
    | 'rule_engine'
    | 'ai_code_review'
    | 'ai_summary'
    | 'ai_fix_suggestion'
    | 'findings_aggregator'
    | 'publish_review_report'
    | 'publish_github_comment'
    | 'create_review_report'
    | 'send_notification';

export type NodeExecutionStatus = 'idle' | 'running' | 'success' | 'failed';

export interface PipelineNode {
    id: string;
    type: PipelineNodeType;
    category: NodeCategory;
    name: string;
    description: string;
    x: number;
    y: number;
    status: NodeExecutionStatus;
    config: Record<string, unknown>;
}

export interface PipelineEdge {
    id: string;
    sourceId: string;
    targetId: string;
}

export interface NodeTemplate {
    type: PipelineNodeType;
    category: NodeCategory;
    name: string;
    description: string;
    icon: string;
    defaultConfig: Record<string, unknown>;
}

export interface ExecutionLogEntry {
    level: 'INFO' | 'SUCCESS' | 'WARN' | 'ERROR';
    message: string;
    timestamp: string;
}

export interface NodeExecutionResult {
    nodeId: string;
    nodeName: string;
    status: NodeExecutionStatus;
    durationMs: number;
    tokenUsage: number;
    summary: string;
    errorMessage?: string;
}

export interface ExecutionRunSummary {
    id: string;
    startedAt: string;
    durationMs: number;
    status: 'success' | 'failed';
}

export interface PipelineExecutionState {
    status: 'idle' | 'running' | 'success' | 'failed';
    executionId: string | null;
    startedAt: string | null;
    durationMs: number | null;
    currentNodeId: string | null;
    tokenUsage: number;
    errorMessage: string | null;
    logs: ExecutionLogEntry[];
    nodeResults: Record<string, NodeExecutionResult>;
}

export interface PipelineSnapshot {
    nodes: PipelineNode[];
    edges: PipelineEdge[];
    selectedNodeId: string | null;
}

export interface ViewportState {
    zoom: number;
    panX: number;
    panY: number;
}

export type ExecutionPanelTab = 'logs' | 'results' | 'overview';
