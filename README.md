# AI Code Review Platform

Nền tảng AI hỗ trợ phân tích Pull Request từ GitHub/GitLab, phát hiện vấn đề mã nguồn và tạo báo cáo review có thể hành động.

> Trạng thái hiện tại: **Phase 1 - Project Foundation** ✅

## 1) Monorepo structure

```text
ai-code-review-platform/
├── frontend/
│   └── angular-app/
├── backend/
├── ai-agent-engine/
├── integrations/
│   ├── github/
│   └── gitlab/
├── infrastructure/
│   ├── docker/
│   ├── postgres/
│   └── redis/
├── docs/
├── docker-compose.yml
└── README.md
```

## 2) Trách nhiệm từng module

- `frontend/angular-app`: UI cho dashboard, repositories, PRs, review reports.
- `backend`: FastAPI REST API, auth, business logic, persistence.
- `ai-agent-engine`: Agent Loop, Tool Registry, Memory, Graph Workflow.
- `integrations`: adapter giao tiếp GitHub/GitLab theo provider abstraction.
- `infrastructure`: Docker + cấu hình dịch vụ hạ tầng cho local/dev.
- `docs`: kiến trúc và tài liệu kỹ thuật.

## 3) Quick start (Phase 1)

### 3.1 Chuẩn bị

1. Copy biến môi trường:
   - `cp .env.example .env`
2. Chỉnh secret/password theo môi trường local.
3. Cấu hình LLM tại UI **Setup > Models** (API key + model lưu trong DB, worker tự đọc). Không cần `OPENAI_API_KEY` trong `.env`.
4. Nếu muốn bật AI tracing với Langfuse, thêm các biến vào `.env`:
   - `LANGFUSE_PUBLIC_KEY`
   - `LANGFUSE_SECRET_KEY`
   - `LANGFUSE_HOST` (ví dụ `https://jp.cloud.langfuse.com`)
   - (tuỳ chọn, tương thích cũ) `LANGFUSE_BASE_URL`

### 3.2 Chạy hệ thống

```bash
docker compose up --build -d
```

### 3.3 Kiểm tra API backend

- Health endpoint: `http://localhost:8000/api/v1/health`

### 3.4 Dừng hệ thống

```bash
docker compose down --remove-orphans
```

## 4) Development commands

- `make up`: build + start toàn bộ service.
- `make down`: stop toàn bộ service.
- `make logs`: xem logs.
- `make backend-test`: chạy test backend.
- `make backend-lint`: kiểm tra lint backend.
- `make backend-format`: format backend.
- `make engine-test`: chạy test AI Agent Engine.
- `make frontend-install`: cài packages frontend.
- `make db-migrate`: chạy Alembic migration cho backend.
- `make db-shell`: mở psql shell vào PostgreSQL container.

## 5) Documentation

- Chi tiết kiến trúc: `docs/architecture.md`
- Module & menu playbook: `docs/module-menu-playbook.md`
- Thiết kế database: `docs/database-design.md`

## 6) Scope đã hoàn thành ở Phase 1

- [x] Khởi tạo monorepo structure
- [x] Khởi tạo Angular app skeleton
- [x] Khởi tạo FastAPI app skeleton
- [x] Khởi tạo AI Agent Engine package skeleton
- [x] Cấu hình PostgreSQL + Redis
- [x] Tạo Docker Compose architecture
- [x] Khai báo biến môi trường chuẩn
- [x] Tài liệu kiến trúc và lệnh phát triển ban đầu

# ai-code-review-platform

# update docker

docker compose ps

# RUN BACKEND

`docker compose up --build -d backend`

# Note:

- để học tốt dùng chat gpt => đọc code => chỉ cách implement từng tính năng => tự làm
