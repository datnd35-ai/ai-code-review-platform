import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';

interface TraceRow { id: string; time: string; pr: string; repo: string; status: 'Success' | 'Failed' | 'Running'; duration: string; tokens: number; cost: string; stages: string[]; }

@Component({ selector: 'app-traces-logs-page', standalone: true, imports: [CommonModule], templateUrl: './traces-logs-page.component.html', styleUrl: './traces-logs-page.component.css', changeDetection: ChangeDetectionStrategy.OnPush })
export class TracesLogsPageComponent {
  readonly search = signal(''); readonly filter = signal('All traces'); readonly selected = signal<TraceRow | null>(null);
  readonly traces: TraceRow[] = [
    { id:'trc_8f21a9c', time:'2 min ago', pr:'#284 · Add OAuth refresh flow', repo:'acme/platform-api', status:'Success', duration:'42.8s', tokens:18420, cost:'$0.084', stages:['PR Intake','Diff Parser','Context Builder','Security Review','Quality Review','Aggregator','Validator'] },
    { id:'trc_7c19b42', time:'8 min ago', pr:'#281 · Fix cache invalidation', repo:'acme/platform-api', status:'Failed', duration:'18.3s', tokens:9210, cost:'$0.041', stages:['PR Intake','Diff Parser','Context Builder','Logic Review','LLM call failed'] },
    { id:'trc_6a03d11', time:'14 min ago', pr:'#96 · Update payment retries', repo:'acme/checkout', status:'Success', duration:'56.1s', tokens:24680, cost:'$0.112', stages:['PR Intake','Diff Parser','Context Builder','Security Review','Logic Review','Quality Review','Aggregator','Validator'] },
    { id:'trc_5d90e21', time:'21 min ago', pr:'#278 · Add request tracing', repo:'acme/platform-api', status:'Running', duration:'12.6s', tokens:5620, cost:'$0.026', stages:['PR Intake','Diff Parser','Context Builder','Security Review · Running'] },
    { id:'trc_4e77f03', time:'1 hour ago', pr:'#92 · Improve webhook handling', repo:'acme/checkout', status:'Success', duration:'38.4s', tokens:15900, cost:'$0.073', stages:['PR Intake','Diff Parser','Context Builder','Logic Review','Aggregator','Validator'] },
  ];
  readonly visible = computed(() => this.traces.filter(t => (this.filter() === 'All traces' || t.status === this.filter()) && `${t.id} ${t.pr} ${t.repo}`.toLowerCase().includes(this.search().toLowerCase())));
  select(trace: TraceRow) { this.selected.set(trace); }
}
