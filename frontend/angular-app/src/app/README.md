# Angular App Architecture (Phase 1)

- `core/`: singleton services, app-wide config.
- `shared/`: shared components, directives, pipes.
- `features/`: feature modules/pages (lazy-loaded ở phase sau).
- `services/`: business/domain services.
- `models/`: TypeScript interfaces/types.
- `guards/`: route guards.
- `interceptors/`: HTTP interceptors.
