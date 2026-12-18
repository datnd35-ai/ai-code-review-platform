# Tài liệu kiến trúc - AI Code Review Platform

## 1) Mục tiêu kiến trúc

Nền tảng được thiết kế theo hướng **modular monorepo** để:

- Tách biệt rõ frontend, backend, AI Agent Engine và integrations.
- Dễ mở rộng workflow AI software engineering trong tương lai.
- Tối ưu phát triển theo phase, giảm coupling giữa các module.

## 2) Cấu trúc module chính

- `frontend/angular-app`: Ứng dụng Angular cho UI dashboard và workflow review.
- `backend`: FastAPI REST API, auth, quản lý dữ liệu và điều phối review job.
- `ai-agent-engine`: Engine độc lập để chạy Agent Loop + Graph Workflow.
- `integrations`: Chứa adapter/provider cho GitHub/GitLab theo interface chung.
- `infrastructure`: Dockerfile, cấu hình PostgreSQL, Redis.
- `docs`: Tài liệu kỹ thuật, kiến trúc, kế hoạch implementation.

## 3) Kiến trúc runtime (Phase 1)

Các service chạy bằng `docker-compose`:

- `frontend` (Angular dev server)
- `backend` (FastAPI)
- `ai-agent-engine` (service/library runtime placeholder)
- `worker` (nền tảng async job placeholder)
- `postgres` (persistent data)
- `redis` (queue/cache/state tạm)

## 4) Nguyên tắc thiết kế

- **Separation of concerns**: mỗi module xử lý một nhóm trách nhiệm.
- **Strong typing**: TypeScript + Pydantic/typing Python.
- **Dependency injection friendly**: backend/engine thiết kế theo interface.
- **Extensibility first**: Tool Registry + Graph Engine dạng composable.
- **Observability-ready**: structured logging, trace context cho job.

## 5) Decision log (Phase 1)

1. Chọn monorepo để đồng bộ phiên bản contract giữa frontend/backend/engine.
2. Tách `ai-agent-engine` thành package độc lập để có thể deploy riêng.
3. Dùng PostgreSQL + Redis ngay từ đầu để tránh đổi kiến trúc queue/state về sau.
4. Chưa thêm vector DB trong MVP để giảm complexity, theo đúng yêu cầu.

## 6) Rủi ro và hướng xử lý

- **Rủi ro dependency mismatch** (Python/Node): pin version trong manifest.
- **Rủi ro local env khác nhau**: chuẩn hóa qua Docker Compose + `.env`.
- **Rủi ro mở rộng workflow AI**: giữ graph engine lightweight nhưng extensible.
- **Rủi ro auth/provider complexity**: trừu tượng provider interface từ sớm (Phase 2).
