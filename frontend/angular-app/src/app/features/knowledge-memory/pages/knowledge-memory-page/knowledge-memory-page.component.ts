import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';

 type MemoryKind = 'Semantic' | 'Episodic' | 'Procedural' | 'Architecture';
 interface MemoryRecord { id: string; title: string; detail: string; kind: MemoryKind; source: string; confidence: number; updated: string; uses: number; tags: string[]; }

@Component({
  selector: 'app-knowledge-memory-page',
  standalone: true,
  templateUrl: './knowledge-memory-page.component.html',
  styleUrl: './knowledge-memory-page.component.css',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class KnowledgeMemoryPageComponent {
  readonly activeTab = signal<'library' | 'retrieval' | 'consolidation'>('library');
  readonly search = signal('');
  readonly filter = signal<'All' | MemoryKind>('All');
  readonly selected = signal<string>('mem-001');
  readonly showAdd = signal(false);
  readonly savedMessage = signal('');
  readonly memories = signal<MemoryRecord[]>([
    { id: 'mem-001', title: 'Prefer early returns for guard clauses', detail: 'In Angular and Python code, validate preconditions at the beginning of a function and return early to reduce nested branches.', kind: 'Semantic', source: 'Review #CR-184 · payments-api', confidence: 0.96, updated: '2h ago', uses: 24, tags: ['code-style', 'readability', 'typescript'] },
    { id: 'mem-002', title: 'Repository uses feature-first Angular structure', detail: 'Organize frontend features under src/app/features. Keep page components, services, models and shared UI separated by responsibility.', kind: 'Architecture', source: 'Repository scan · web-client', confidence: 0.99, updated: 'Yesterday', uses: 18, tags: ['angular', 'architecture', 'frontend'] },
    { id: 'mem-003', title: 'Null handling regression in PR #142', detail: 'A missing optional customer profile caused a runtime exception in invoice generation. Add explicit null guards and a regression test for absent profiles.', kind: 'Episodic', source: 'Resolved finding · PR #142', confidence: 0.91, updated: '3 days ago', uses: 7, tags: ['bug-pattern', 'null-safety', 'regression'] },
    { id: 'mem-004', title: 'API clients must not retry non-idempotent writes', detail: 'Retry policy for POST operations must be guarded by idempotency keys or explicit server guarantees. Prefer bounded retries with jitter for safe operations.', kind: 'Semantic', source: 'Team review rule · API reliability', confidence: 0.94, updated: '4 days ago', uses: 12, tags: ['api', 'reliability', 'security'] },
    { id: 'mem-005', title: 'Skill: inspect auth boundary on changed routes', detail: 'When a PR adds or changes an endpoint, identify the auth middleware, verify permission checks and confirm unauthorized paths are covered by tests.', kind: 'Procedural', source: 'Review skill · security-review', confidence: 0.88, updated: 'Last week', uses: 31, tags: ['security', 'workflow', 'skill'] },
    { id: 'mem-006', title: 'Prefer shared DTO validation over controller checks', detail: 'Request validation belongs in reusable DTO/schema validation. Controllers should orchestrate and avoid duplicating field-level validation.', kind: 'Semantic', source: 'Review #CR-176 · backend-api', confidence: 0.87, updated: 'Last week', uses: 9, tags: ['nestjs', 'validation', 'maintainability'] },
  ]);
  readonly filteredMemories = computed(() => this.memories().filter(m => (this.filter() === 'All' || m.kind === this.filter()) && `${m.title} ${m.detail} ${m.tags.join(' ')}`.toLowerCase().includes(this.search().toLowerCase())));
  readonly selectedMemory = computed(() => this.memories().find(m => m.id === this.selected()) ?? this.filteredMemories()[0] ?? null);
  readonly semanticCount = computed(() => this.memories().filter(m => m.kind === 'Semantic').length);
  readonly selectedCount = computed(() => this.memories().length);
  readonly totalUses = computed(() => this.memories().reduce((n, m) => n + m.uses, 0));
  selectMemory(id: string): void { this.selected.set(id); }
  setTab(tab: 'library' | 'retrieval' | 'consolidation'): void { this.activeTab.set(tab); }
  saveMemory(): void { this.showAdd.set(false); this.savedMessage.set('Memory draft saved locally for this UI preview.'); }
  dismissMessage(): void { this.savedMessage.set(''); }
  consolidate(): void { this.savedMessage.set('Consolidation preview complete · 3 candidates reviewed · no records changed.'); }
}
