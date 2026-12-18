import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';

type EvalStatus = 'Passed' | 'Failed' | 'Running';
interface EvalRun { id:string; name:string; target:string; status:EvalStatus; score:number; tests:number; passed:number; duration:string; date:string; }
@Component({ selector:'app-evaluations-page', standalone:true, imports:[CommonModule], templateUrl:'./evaluations-page.component.html', styleUrl:'./evaluations-page.component.css', changeDetection:ChangeDetectionStrategy.OnPush })
export class EvaluationsPageComponent {
 readonly tab=signal('Runs'); readonly search=signal(''); readonly filter=signal('All statuses'); readonly selected=signal<EvalRun|null>(null);
 readonly runs:EvalRun[]=[
 {id:'eval_9c31a2',name:'PR Review Quality · v1.4',target:'acme/platform-api · PR #284',status:'Passed',score:92,tests:24,passed:22,duration:'1m 42s',date:'12 min ago'},
 {id:'eval_8b20d1',name:'Security Rules Regression',target:'acme/platform-api · PR #281',status:'Failed',score:68,tests:18,passed:12,duration:'58s',date:'34 min ago'},
 {id:'eval_7a19f0',name:'Review Accuracy Benchmark',target:'acme/checkout · PR #96',status:'Passed',score:89,tests:30,passed:27,duration:'2m 16s',date:'1 hour ago'},
 {id:'eval_6d12e8',name:'Prompt Baseline · v2.0',target:'acme/platform-api · branch main',status:'Passed',score:95,tests:20,passed:19,duration:'1m 08s',date:'Yesterday'}
 ];
 readonly visible=computed(()=>this.runs.filter(r=>(this.filter()==='All statuses'||r.status===this.filter())&&(r.name+' '+r.target+' '+r.id).toLowerCase().includes(this.search().toLowerCase())));
}
