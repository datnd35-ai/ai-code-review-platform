# Kế hoạch triển khai Phase 1 (Project Foundation)

## Mục tiêu

Thiết lập nền tảng monorepo có thể chạy local/dev ổn định, làm base cho các phase tiếp theo.

## Deliverables

1. Cấu trúc thư mục chuẩn theo kiến trúc yêu cầu.
2. Frontend Angular skeleton (Angular 18+, lazy-ready).
3. Backend FastAPI skeleton (modular layout).
4. AI Agent Engine package skeleton.
5. Docker Compose cho frontend/backend/engine/worker/postgres/redis.
6. Bộ biến môi trường `.env.example`.
7. README + architecture docs bằng tiếng Việt.

## Quyết định kỹ thuật chính

- Dùng Docker Compose làm chuẩn môi trường local/dev.
- Backend và Agent Engine đóng gói độc lập để scale riêng.
- Worker tách process riêng để phục vụ async review jobs.
- Không implement business workflow Phase 2+ trong Phase 1.

## Rủi ro chính

- Cần đồng bộ version Python/Node giữa local và Docker.
- Worker hiện tại mới là bootstrap placeholder, chưa có queue logic hoàn chỉnh.
- OAuth providers sẽ thêm ở Phase 2, nên endpoint tích hợp hiện chưa active.
