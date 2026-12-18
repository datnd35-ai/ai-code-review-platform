# AI Implementation Plan – AI Code Review Platform

> Cập nhật: 2026-12-13  
> Phạm vi: `ai-agent-engine` + tích hợp `backend`

Tài liệu này note lại kế hoạch implement phần AI dựa trên:

- `docs/ai-agent-engine/AI Code Review Platform.md`
- `docs/ai-agent-engine/Implementation Guide.md`
- Hiện trạng code trong `ai-agent-engine/` và `backend/`

---

## 1) Hiện trạng nhanh

### Đã có

- Khung kiến trúc cơ bản của engine:
  - `context/context_builder.py`
  - `agents/review_agent.py`
  - `reviewers/*`
  - `validators/review_validator.py`
  - `harness/agent_loop.py`, `harness/agent_runner.py`
  - `workflows/review_workflow.py`
- `ToolRegistry` + `ToolExecutor` đã có skeleton.
- Backend đã có model dữ liệu review:
  - `CodeReview` (`status`, `total_findings`, `llm_model`, ...)
  - `ReviewFinding` (`severity`, `category`, `file_path`, `line_number`, ...)

### Chưa có / còn thiếu

- Chưa có LLM provider chạy thật (reviewer hiện tại chủ yếu rule-based).
- Chưa có toolset phân tích code thực tế (read/search/related files).
- Chưa có luồng worker chạy review job end-to-end và lưu findings vào DB.
- Chưa có framework đánh giá chất lượng AI (precision/latency/cost).

---

## 2) Mục tiêu MVP AI (ưu tiên gần)

Mục tiêu là chạy được 1 PR review thật theo pipeline:

1. Nhận task review PR.
2. Build context đủ dùng và tiết kiệm token.
3. Agent gọi LLM + tools để phân tích.
4. Validate findings theo schema và evidence.
5. Lưu vào `code_reviews` + `review_findings`.
6. Trả dữ liệu để frontend hiển thị.

### Success criteria

- Review xong 1 PR thật, status `completed`.
- Có findings hợp lệ trong DB.
- Mapping severity/category đúng enum backend.
- API đọc findings trả dữ liệu nhất quán.

---

## 3) Contract dữ liệu cần khóa sớm

## Input task vào AI engine

- `repository_full_name`
- `pull_request_id`
- `pull_request_number`
- `base_sha`, `head_sha`
- `changed_files`
- `diff_by_file` (hoặc full patch + metadata)
- `labels` / `language_hints` (optional)

## Output findings từ AI engine

Mỗi finding cần có:

- `file_path`
- `line_number`
- `severity` (`critical|high|medium|low|info`)
- `category` (`logic|security|performance|code_quality|best_practice`)
- `title`
- `description`
- `recommendation` (optional)
- `suggested_fix` (optional)
- `evidence` (snippet hoặc lý do cụ thể)

## Error mode

- Invalid JSON từ LLM → parse fallback + reject finding lỗi format.
- Timeout model/tool → retry giới hạn + mark error.
- File/line không hợp lệ → validator loại finding đó.

---

## 4) Lộ trình triển khai theo phase

## Phase A – Core AI thật (Tuần 1)

### Việc làm

- Thêm module LLM provider trong `ai-agent-engine`:
  - `llm/provider.py` (interface)
  - `llm/openai_provider.py` (hoặc provider đầu tiên)
  - timeout, retry, token usage metadata
- Nâng `ReviewAgent` để gọi LLM và nhận structured output.
- Chuẩn hóa prompt cho `logic/security/quality`.
- Nâng `ReviewValidator` (schema + enum + file/line checks).
- Viết test với mock provider.

### Deliverable

- Agent chạy được với LLM thật và trả findings theo schema.

---

## Phase B – Tools + Context Engineering (Tuần 2)

### Việc làm

- Bổ sung tools MVP:
  - `get_file_content`
  - `search_symbol`
  - `find_related_tests`
- Nâng `ContextBuilder`:
  - parse diff theo file/hunk
  - thêm related context có chọn lọc theo token budget
- Cập nhật `AgentLoop` cho flow tool-calling nhiều vòng.

### Deliverable

- Finding có evidence tốt hơn, giảm hallucination.

---

## Phase C – Backend Integration End-to-End (Tuần 3)

### Việc làm

- Tạo `backend/app/services/code_review_service.py` để orchestration review.
- Nâng `backend/app/worker.py` để xử lý review jobs.
- Mapping output AI → `CodeReview` / `ReviewFinding`.
- Đồng bộ endpoint lấy findings từ DB thật.

### Deliverable

- Trigger review từ backend, worker xử lý, dữ liệu lưu DB và API đọc được.

---

## Phase D – Evaluation + Observability + Guardrails (Tuần 4)

### Việc làm

- Execution trace: log bước chạy, tool calls, latency, token.
- Evaluation harness: bộ PR mẫu + expected findings.
- Guardrails:
  - max iterations
  - max token/file
  - timeout per review
  - fallback strategy khi model fail

### Deliverable

- Có báo cáo metric cơ bản: chất lượng, tốc độ, chi phí/review.

---

## 5) Backlog kỹ thuật theo file (gợi ý triển khai)

1. `ai-agent-engine/src/agent_engine/llm/` (new)
2. `ai-agent-engine/src/agent_engine/agents/review_agent.py`
3. `ai-agent-engine/src/agent_engine/validators/review_validator.py`
4. `ai-agent-engine/src/agent_engine/context/context_builder.py`
5. `ai-agent-engine/src/agent_engine/tools/` (thêm tools mới)
6. `backend/app/services/code_review_service.py` (new)
7. `backend/app/worker.py`
8. `backend/app/api/v1/endpoints/code_reviews.py`
9. Tests ở:
   - `ai-agent-engine/tests/`
   - `backend/tests/`

---

## 6) Rủi ro & hướng xử lý

- Hallucination file/line → strict validator + evidence bắt buộc.
- False positive cao → rubric severity rõ + evaluation set.
- Cost tăng nhanh → token budget + chỉ ưu tiên changed files.
- PR lớn gây timeout → batching theo file + giới hạn vòng lặp.
- Mismatch enum backend/engine → khóa mapping ngay từ Phase A.

---

## 7) Definition of Done (MVP)

- [ ] Có thể chạy review 1 PR thật bằng worker.
- [ ] `CodeReview.status = completed` khi thành công.
- [ ] Findings lưu đúng schema vào `review_findings`.
- [ ] API findings trả dữ liệu ổn định cho frontend.
- [ ] Có test tối thiểu cho luồng happy path + 1-2 edge cases.

---

## 8) Gợi ý task đầu tiên để bắt đầu ngay

- Tạo `llm/provider.py` + `llm/openai_provider.py`.
- Refactor `ReviewAgent` để nhận dependency provider.
- Viết test mock provider cho output JSON hợp lệ/không hợp lệ.
- Nâng `ReviewValidator` để enforce schema backend.

Khi 4 task này xong, hệ thống sẽ có nền tảng tốt để nối sang worker/backend ở phase kế tiếp.
