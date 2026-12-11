import { ChangeDetectionStrategy, Component, Input, computed, inject } from '@angular/core';
import { ActivatedRoute } from '@angular/router';

@Component({
    selector: 'app-coming-soon-page',
    standalone: true,
    template: `
    <section class="coming-soon">
      <p class="kicker">WORKSPACE MODULE</p>
      <h1>{{ resolvedTitle() }}</h1>
      <p>{{ resolvedDescription() }}</p>
    </section>
  `,
    styles: [
        `
      .coming-soon {
        border: 1px solid var(--rule);
        border-radius: 4px;
        background: var(--surface-paper);
        padding: 1rem;
      }

      .kicker {
        margin: 0;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        font-size: 0.68rem;
        color: var(--text-faint);
        font-family: var(--font-mono);
      }

      h1 {
        margin: 0.35rem 0;
        font-family: var(--font-serif);
      }

      p {
        color: var(--text-muted);
      }
    `,
    ],
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ComingSoonPageComponent {
    private readonly route = inject(ActivatedRoute);

    @Input() title = 'Coming soon';
    @Input() description = 'This area will be implemented in later phases.';

    readonly resolvedTitle = computed<string>(() =>
        (this.route.snapshot.data['title'] as string | undefined) ?? this.title,
    );

    readonly resolvedDescription = computed<string>(() =>
        (this.route.snapshot.data['description'] as string | undefined) ?? this.description,
    );
}
