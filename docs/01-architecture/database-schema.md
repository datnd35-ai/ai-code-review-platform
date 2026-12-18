# Database Design (Initial MVP)

Tài liệu này mô tả schema PostgreSQL ban đầu cho Demo MVP.

## Mục tiêu thiết kế

- Lưu được luồng chính: user -> repository -> pull request -> code review -> findings/comments.
- Dễ mở rộng cho các phase sau (token usage, execution trace, feedback).
- Ràng buộc dữ liệu tối thiểu để tránh duplicate.

## Bảng chính

1. `users`
   - Người dùng của hệ thống.
   - Unique: `email`.

2. `github_accounts`
   - Tài khoản provider đã kết nối (MVP dùng `github`).
   - FK: `user_id -> users.id`.
   - Unique: (`provider`, `provider_account_id`).

3. `repositories`
   - Repository người dùng quản lý.
   - FK: `owner_id -> users.id`.
   - Unique: (`provider`, `external_id`), `full_name`.

4. `pull_requests`
   - Metadata PR theo từng repository.
   - FK: `repository_id -> repositories.id`.
   - Unique: (`repository_id`, `number`).
   - Enum: `pull_request_state` = `open|closed|merged`.

5. `code_reviews`
   - Một lần chạy review AI cho 1 PR.
   - FK: `pull_request_id -> pull_requests.id`, `requested_by_user_id -> users.id`.
   - Enum: `review_status` = `pending|running|completed|failed`.

6. `review_findings`
   - Danh sách issue AI phát hiện.
   - FK: `code_review_id -> code_reviews.id`.
   - Enum severity: `critical|high|medium|low|info`.
   - Enum category: `logic|security|performance|code_quality|best_practice`.

7. `review_comments`
   - Comment/suggestion liên quan một review hoặc finding.
   - FK: `code_review_id -> code_reviews.id`, `finding_id -> review_findings.id` (nullable).
   - Enum: `review_comment_type` = `ai_suggestion|reviewer_note|system`.

## Chuẩn timestamp và ID

- Mọi bảng dùng UUID primary key.
- Mọi bảng có `created_at`, `updated_at` (timezone aware).
- PostgreSQL local được set timezone UTC qua `infrastructure/postgres/init.sql`.

## Migration

Migration khởi tạo schema nằm tại:

- `backend/alembic/versions/20261212_0001_initial_mvp_schema.py`

## Cách áp dụng schema

Khi chạy Docker Compose, backend tự chạy `alembic upgrade head` trước khi start API.
Ngoài ra có thể chạy thủ công qua Make:

- `make db-migrate`
