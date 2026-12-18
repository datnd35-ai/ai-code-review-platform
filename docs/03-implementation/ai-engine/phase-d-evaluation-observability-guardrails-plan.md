# Phase D – Kế hoạch Đánh giá, Khả năng Quan sát và Cơ chế Bảo vệ (Evaluation, Observability & Guardrails Plan)

> **Trọng tâm:** Đo lường chất lượng review và giúp quá trình thực thi agent có thể truy vết, kiểm soát chi phí và đảm bảo an toàn  
> **Phụ thuộc:** Luồng review Phase A–C đã hoạt động

## Goal

Thiết lập phương pháp có thể lặp lại để đo lường chất lượng AI Review và kiểm tra quá trình thực thi agent, đồng thời áp dụng các giới hạn và cơ chế kiểm soát an toàn.

## Workstreams

### Evaluation (Đánh giá)

- Xây dựng bộ dữ liệu PR/diff được chọn lọc, kèm findings kỳ vọng và labels.
- Đo lường precision, recall, false-positive rate và tính hợp lệ của evidence.
- So sánh các phiên bản prompt, model và chiến lược context/tool.
- Theo dõi regression benchmarks và lịch sử các lần chạy evaluation.

### Observability (Khả năng Quan sát)

- Ghi nhận review run, LLM requests, tool calls, context selection, retries và validation.
- Thu thập latency, token usage, chi phí ước tính và các nhóm lỗi (error categories).
- Bổ sung correlation IDs và structured traces/logs.
- Tránh ghi log secrets hoặc nội dung source code không giới hạn.

### Guardrails (Cơ chế Bảo vệ)

- Thực thi các giới hạn phạm vi repository của tools và policy đối với sensitive files.
- Giới hạn iterations, tool calls, thời gian, kích thước output và token usage.
- Validate tool inputs và structured findings.
- Xử lý an toàn khi quá trình thực thi chưa hoàn tất hoặc xảy ra lỗi từ provider/tool.
- Bổ sung human feedback và release thresholds như các phần mở rộng trong tương lai.

## Candidate modules

- `evaluations/` hoặc evaluation package hiện có – Datasets, runner, metrics
- `observability/` hoặc trace/log infrastructure hiện có – Spans và events
- `validators/` – Kiểm tra output/evidence
- `harness/` – Limits, cancellation và execution telemetry
- Backend models/API – Evaluation runs, traces, usage và cost
- Frontend Evaluations, Traces & Logs, Usage & Cost screens

## Acceptance criteria

- [ ] Evaluation có thể chạy trên một fixture dataset cố định.
- [ ] Quality metrics và regression results được lưu trữ và có thể tái tạo.
- [ ] Mỗi review có các agent/tool/provider events có thể truy vết.
- [ ] Token usage, latency và chi phí ước tính có sẵn cho từng run.
- [ ] Guardrail violations và failure reasons được ghi nhận.
- [ ] Không có secrets hoặc nội dung repository không giới hạn được ghi ra logs.
