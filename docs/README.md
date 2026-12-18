# AI Code Review Platform – Documentation

Tài liệu được tổ chức theo mục đích sử dụng và tiến trình triển khai. Bắt đầu từ roadmap để hiểu phạm vi, sau đó xem architecture và các phase implementation.

## Documentation map

```text
docs/
├── 00-overview/
│   └── product-mvp-roadmap.md
├── 01-architecture/
│   ├── system-architecture.md
│   ├── database-schema.md
│   └── ai-engine/
│       ├── ai-engine-overview.md
│       ├── ai-engine-implementation-guide.md
│       └── context-engineering-concepts.md
├── 02-product/
│   └── module-and-navigation-guide.md
├── 03-implementation/
│   ├── project-foundation/
│   │   └── phase-01-foundation-plan.md
│   └── ai-engine/
│       ├── implementation-status-and-roadmap.md
│       ├── phase-a-core-ai-plan.md
│       ├── phase-b-tools-context-engineering-plan.md
│       ├── phase-c-backend-integration-plan.md
│       └── phase-d-evaluation-observability-guardrails-plan.md
└── 05-guides/
    ├── github-enterprise-import-wizard.md
    └── onedev-pull-request-test-notes.md
```

## Where to look

- **Product scope and MVP timeline:** `00-overview/product-mvp-roadmap.md`
- **System and data architecture:** `01-architecture/`
- **AI Engine concepts and source module guide:** `01-architecture/ai-engine/`
- **UI modules and navigation:** `02-product/module-and-navigation-guide.md`
- **Implementation plans, status, and phase deliverables:** `03-implementation/`
- **Provider setup and practical guides:** `05-guides/`

## AI Engine implementation phases

| Phase | Focus | Main outcome |
|---|---|---|
| A | Core AI | LLM-backed review, structured output and validation |
| B | Tools + Context Engineering | Repository tools, selective context and multi-round tool calling |
| C | Backend Integration | Review job lifecycle, persistence and API integration |
| D | Evaluation, Observability & Guardrails | Quality metrics, traces, cost tracking and safe execution |

## Documentation conventions

- Use lowercase kebab-case filenames.
- Keep architecture explanations separate from implementation plans.
- Each phase plan should include goal, current state/dependencies, file changes, implementation steps, diagrams, tests, deliverables, acceptance criteria and risks.
- Update the relevant phase plan and `implementation-status-and-roadmap.md` when implementation status changes.
