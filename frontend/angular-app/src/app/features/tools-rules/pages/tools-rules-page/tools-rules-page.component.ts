import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';

type ToolCategory = 'GitHub' | 'Code Analysis' | 'Repository' | 'AI / Memory' | 'Utility';
interface AgentTool { id: string; name: string; description: string; category: ToolCategory; source: string; status: 'Enabled' | 'Disabled'; risk: 'Low' | 'Medium' | 'High'; calls: number; latency: string; permission: string; }
interface ReviewRule { id: string; name: string; description: string; category: 'Security' | 'Quality' | 'Architecture' | 'Reliability'; severity: 'Critical' | 'High' | 'Medium' | 'Low'; enabled: boolean; scope: string; }
@Component({ selector: 'app-tools-rules-page', standalone: true, templateUrl: './tools-rules-page.component.html', styleUrl: './tools-rules-page.component.css', changeDetection: ChangeDetectionStrategy.OnPush })
export class ToolsRulesPageComponent {
    readonly activeTab = signal<'tools' | 'rules' | 'permissions'>('tools'); readonly search = signal(''); readonly category = signal('All categories'); readonly selectedToolId = signal('tool-01'); readonly showAddTool = signal(false); readonly notice = signal('');
    readonly tools = signal<AgentTool[]>([
        { id: 'tool-01', name: 'get_pull_request', description: 'Fetch PR metadata, description, author and changed file list.', category: 'GitHub', source: 'GitHub adapter', status: 'Enabled', risk: 'Low', calls: 128, latency: '142 ms', permission: 'Read pull requests' },
        { id: 'tool-02', name: 'get_file_content', description: 'Read a repository file at the PR base or head revision.', category: 'Repository', source: 'Repository adapter', status: 'Enabled', risk: 'Low', calls: 96, latency: '210 ms', permission: 'Read repository contents' },
        { id: 'tool-03', name: 'search_code', description: 'Search codebase for symbols, references and related implementation.', category: 'Code Analysis', source: 'Code context tools', status: 'Enabled', risk: 'Low', calls: 74, latency: '380 ms', permission: 'Read repository contents' },
        { id: 'tool-04', name: 'analyze_diff', description: 'Parse changed hunks and classify files by language and risk.', category: 'Code Analysis', source: 'Diff pipeline', status: 'Enabled', risk: 'Low', calls: 128, latency: '96 ms', permission: 'Local diff access' },
        { id: 'tool-05', name: 'retrieve_memory', description: 'Retrieve repository conventions, prior incidents and review skills.', category: 'AI / Memory', source: 'Memory service', status: 'Enabled', risk: 'Medium', calls: 51, latency: '245 ms', permission: 'Read project memory' },
        { id: 'tool-06', name: 'run_static_analysis', description: 'Run configured linters and security scanners against changed code.', category: 'Code Analysis', source: 'Analysis sandbox', status: 'Disabled', risk: 'High', calls: 0, latency: '—', permission: 'Execute sandboxed commands' },
        { id: 'tool-07', name: 'create_review_comment', description: 'Publish an approved finding as a PR review comment.', category: 'GitHub', source: 'GitHub adapter', status: 'Disabled', risk: 'High', calls: 0, latency: '—', permission: 'Write pull request review' },
        { id: 'tool-08', name: 'validate_finding', description: 'Verify finding schema, changed-line location and evidence quality.', category: 'Utility', source: 'Review validator', status: 'Enabled', risk: 'Low', calls: 128, latency: '18 ms', permission: 'No external access' }]);
    readonly rules = signal<ReviewRule[]>([
        { id: 'rule-01', name: 'No secrets in source code', description: 'Detect credentials, API keys, tokens and private keys committed in changed files.', category: 'Security', severity: 'Critical', enabled: true, scope: 'All repositories' },
        { id: 'rule-02', name: 'Validate untrusted input', description: 'Check validation, sanitization and injection risks at trust boundaries.', category: 'Security', severity: 'High', enabled: true, scope: 'Backend · API · Web' },
        { id: 'rule-03', name: 'Avoid swallowed exceptions', description: 'Flag empty catch blocks and errors hidden without logging or recovery.', category: 'Reliability', severity: 'Medium', enabled: true, scope: 'All languages' },
        { id: 'rule-04', name: 'Respect module boundaries', description: 'Identify cross-layer imports and dependencies that violate repository architecture.', category: 'Architecture', severity: 'High', enabled: true, scope: 'Repository architecture' },
        { id: 'rule-05', name: 'Require regression coverage', description: 'Recommend tests for changed behavior and bug fixes where coverage is missing.', category: 'Quality', severity: 'Medium', enabled: true, scope: 'Changed code' },
        { id: 'rule-06', name: 'Avoid premature abstraction', description: 'Flag unnecessary indirection or abstraction without a reuse need.', category: 'Quality', severity: 'Low', enabled: false, scope: 'All repositories' }]);
    readonly filteredTools = computed(() => this.tools().filter(t => (this.category() === 'All categories' || t.category === this.category()) && `${t.name} ${t.description} ${t.category} ${t.source}`.toLowerCase().includes(this.search().toLowerCase())));
    readonly selectedTool = computed(() => this.tools().find(t => t.id === this.selectedToolId()) ?? this.filteredTools()[0] ?? null); readonly enabledTools = computed(() => this.tools().filter(t => t.status === 'Enabled').length); readonly enabledRules = computed(() => this.rules().filter(r => r.enabled).length); readonly totalCalls = computed(() => this.tools().reduce((n, t) => n + t.calls, 0));
    toolIcon(category: ToolCategory): string {
        switch (category) {
            case 'GitHub':
                return '⌘';
            case 'AI / Memory':
                return '◈';
            case 'Utility':
                return '✓';
            default:
                return '⌁';
        }
    }
    setTab(tab: 'tools' | 'rules' | 'permissions') { this.activeTab.set(tab); } selectTool(id: string) { this.selectedToolId.set(id); } toggleTool(id: string) { this.tools.update(a => a.map(t => t.id === id ? { ...t, status: t.status === 'Enabled' ? 'Disabled' : 'Enabled' } : t)); this.notice.set('Tool configuration updated locally.'); } toggleRule(id: string) { this.rules.update(a => a.map(r => r.id === id ? { ...r, enabled: !r.enabled } : r)); this.notice.set('Rule state updated locally.'); } save() { this.notice.set('Draft configuration saved in this UI preview. No backend changes were made.'); } closeNotice() { this.notice.set(''); }
}
