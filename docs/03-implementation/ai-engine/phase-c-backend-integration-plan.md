# Phase C – Kế hoạch tích hợp Backend (Backend Integration Plan)

> **Trọng tâm:** Kết nối quá trình thực thi AI Engine Review với vòng đời job của backend và cơ chế lưu trữ dữ liệu (Persistence)  
> **Phụ thuộc:** Phase A và Phase B

## Goal

Thực thi AI Review thông qua workflow của ứng dụng, theo dõi trạng thái và lưu trữ các findings đã được validate để frontend và API có thể truy xuất một review report nhất quán.

## Workstreams

1. Xác định contract request/response ổn định giữa backend và engine.
2. Tạo hoặc điều phối một review job khi có yêu cầu review PR.
3. Thực thi review trong worker/background process thay vì chặn các API request.
4. Theo dõi vòng đời: `pending → running → completed | failed`.
5. Lưu trữ review metadata, model usage, findings và evidence.
6. Cung cấp review status và findings thông qua API endpoints.
7. Xử lý retry, cancellation, duplicate requests và failure recovery.

## Files to inspect/update

Các đường dẫn chính xác cần tuân theo convention hiện tại của backend:

- `backend/.../schemas/review*.py` – Request/response contracts
- `backend/.../services/review*.py` – Điều phối xử lý và persistence
- `backend/.../routers/review*.py` – API endpoints
- `backend/.../models/code_review.py` và `review_finding.py` – Các entity được lưu trữ
- `worker/...` hoặc worker entrypoint hiện có – Thực thi bất đồng bộ
- `integrations/...` – Các contract của PR/diff adapter
- `ai-agent-engine/...` – Public engine entrypoint và typed result
- Backend và integration tests – Kiểm thử lifecycle, persistence và API contract

## Acceptance criteria

- [ ] API chấp nhận review request và trả về review/job identifier.
- [ ] Job chạy bất đồng bộ và các trạng thái chuyển đổi được lưu trữ.
- [ ] Review hoàn thành lưu trữ findings và evidence đã được validate.
- [ ] API trả về review status và finding data theo contract ổn định.
- [ ] Failure và retry behavior có thể quan sát được và được kiểm thử.
- [ ] Các review request trùng lặp được xử lý theo một policy rõ ràng.
