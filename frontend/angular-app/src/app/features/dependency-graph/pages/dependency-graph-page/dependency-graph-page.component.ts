import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';

type GraphStatus = 'ready' | 'success' | 'running';
interface GraphNode {
  id: string; title: string; subtitle: string; category: string; icon: string;
  x: number; y: number; status: 'success' | 'idle' | 'conditional';
  description: string; model?: string; details: string[];
}
interface GraphEdge { from: string; to: string; label?: string; }

@Component({
  selector: 'app-dependency-graph-page',
  standalone: true,
  templateUrl: './dependency-graph-page.component.html',
  styleUrl: './dependency-graph-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DependencyGraphPageComponent {
  readonly graphStatus = signal<GraphStatus>('success');
  readonly selectedNodeId = signal('context-builder');
  readonly showExecution = signal(true);
  readonly nodes: GraphNode[] = [
    { id: 'pr-trigger', title: 'Pull Request Event', subtitle: 'GitHub webhook / manual', category: 'TRIGGER', icon: '↗', x: 40, y: 250, status: 'success', description: 'Khởi tạo review khi PR được mở, cập nhật hoặc chạy thủ công.', details: ['Repository + PR metadata', 'Base / head SHA', 'Changed files list'] },
    { id: 'diff-fetcher', title: 'Diff & File Fetcher', subtitle: 'GitHub Integration', category: 'INGESTION', icon: '⇣', x: 300, y: 250, status: 'success', description: 'Lấy diff, file thay đổi và metadata liên quan từ GitHub.', details: ['Fetch pull request diff', 'Normalize file paths', 'Skip binary / generated files'] },
    { id: 'context-builder', title: 'Context Builder', subtitle: 'Code + Repo Context', category: 'CONTEXT', icon: '▤', x: 560, y: 250, status: 'success', description: 'Chuẩn bị context phù hợp cho các reviewer, giảm token và tăng độ chính xác.', details: ['Diff chunks + surrounding code', 'Repository conventions', 'Related files / dependency hints'] },
    { id: 'logic-review', title: 'Logic Reviewer', subtitle: 'Correctness & edge cases', category: 'AI REVIEWER', icon: '⌘', x: 850, y: 90, status: 'success', description: 'Phân tích bug logic, xử lý sai dữ liệu và các edge case trong thay đổi.', model: 'GPT-4o', details: ['Detect logic defects', 'Check boundary conditions', 'Return structured findings'] },
    { id: 'security-review', title: 'Security Reviewer', subtitle: 'OWASP / secure coding', category: 'AI REVIEWER', icon: '⬡', x: 850, y: 250, status: 'success', description: 'Tìm vấn đề bảo mật trong diff và context, ưu tiên finding có thể khai thác.', model: 'GPT-4o mini', details: ['Injection / auth / data exposure', 'Validate security impact', 'Attach evidence and CWE when known'] },
    { id: 'quality-review', title: 'Quality Reviewer', subtitle: 'Maintainability & standards', category: 'AI REVIEWER', icon: '◈', x: 850, y: 410, status: 'success', description: 'Đánh giá chất lượng, khả năng bảo trì và consistency với codebase.', model: 'GPT-4o mini', details: ['Complexity / duplication', 'Naming and conventions', 'Actionable suggestions'] },
    { id: 'merge-findings', title: 'Findings Aggregator', subtitle: 'Deduplicate & rank', category: 'ORCHESTRATION', icon: '⊕', x: 1160, y: 250, status: 'success', description: 'Gom kết quả reviewer, loại trùng lặp và chuẩn hóa severity / confidence.', details: ['Merge parallel outputs', 'Deduplicate similar findings', 'Rank by severity and confidence'] },
    { id: 'validator', title: 'Review Validator', subtitle: 'Evidence & schema checks', category: 'VALIDATION', icon: '✓', x: 1420, y: 250, status: 'success', description: 'Kiểm tra finding có đúng schema, line number hợp lệ và đủ bằng chứng.', details: ['Schema / enum validation', 'File and line range validation', 'Reject unsupported claims'] },
    { id: 'severity-gate', title: 'Severity Gate', subtitle: 'Decision / conditional route', category: 'ROUTER', icon: '◇', x: 1680, y: 250, status: 'conditional', description: 'Chọn nhánh xử lý dựa trên finding sau validation.', details: ['Critical / high findings → publish comments', 'No actionable findings → clean review', 'Invalid output → retry or mark partial'] },
    { id: 'publish-review', title: 'Publish Review', subtitle: 'GitHub comments + report', category: 'OUTPUT', icon: '↑', x: 1940, y: 150, status: 'idle', description: 'Đăng review summary và inline comments lên Pull Request.', details: ['Post review summary', 'Publish inline comments', 'Persist review result'] },
    { id: 'persist-review', title: 'Review History', subtitle: 'PostgreSQL + Observability', category: 'STORAGE', icon: '▣', x: 1940, y: 370, status: 'idle', description: 'Lưu kết quả, metrics và liên kết trace để phục vụ review history.', details: ['Store findings and status', 'Capture token / latency metrics', 'Link Langfuse trace ID'] },
  ];
  readonly edges: GraphEdge[] = [
    { from: 'pr-trigger', to: 'diff-fetcher' }, { from: 'diff-fetcher', to: 'context-builder' },
    { from: 'context-builder', to: 'logic-review' }, { from: 'context-builder', to: 'security-review' }, { from: 'context-builder', to: 'quality-review' },
    { from: 'logic-review', to: 'merge-findings' }, { from: 'security-review', to: 'merge-findings' }, { from: 'quality-review', to: 'merge-findings' },
    { from: 'merge-findings', to: 'validator' }, { from: 'validator', to: 'severity-gate' },
    { from: 'severity-gate', to: 'publish-review', label: 'Actionable' }, { from: 'severity-gate', to: 'persist-review', label: 'All results' },
  ];
  readonly selectedNode = computed(() => this.nodes.find(n => n.id === this.selectedNodeId()) ?? this.nodes[0]);
  readonly successCount = computed(() => this.nodes.filter(n => n.status === 'success').length);
  readonly selectedNodeIncomingCount = computed(() => {
    const nodeId = this.selectedNodeId();
    return this.edges.filter(e => e.to === nodeId).length;
  });
  readonly selectedNodeOutgoingCount = computed(() => {
    const nodeId = this.selectedNodeId();
    return this.edges.filter(e => e.from === nodeId).length;
  });
  readonly selectedFilter = signal<'all' | 'ai' | 'system'>('all');

  selectNode(id: string): void { this.selectedNodeId.set(id); }
  edgePath(edge: GraphEdge): string {
    const source = this.nodes.find(n => n.id === edge.from)!;
    const target = this.nodes.find(n => n.id === edge.to)!;
    const sx = source.x + 210, sy = source.y + 56, tx = target.x, ty = target.y + 56;
    const curve = Math.max(45, Math.abs(tx - sx) * .38);
    return `M ${sx} ${sy} C ${sx + curve} ${sy}, ${tx - curve} ${ty}, ${tx} ${ty}`;
  }
  nodeVisible(node: GraphNode): boolean {
    const filter = this.selectedFilter();
    return filter === 'all' || (filter === 'ai' && node.category === 'AI REVIEWER') || (filter === 'system' && node.category !== 'AI REVIEWER');
  }
  runDemo(): void {
    this.graphStatus.set('running');
    this.showExecution.set(true);
    this.graphStatus.set('success');
  }
}
