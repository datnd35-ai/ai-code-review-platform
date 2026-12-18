# AI Code Review Platform – Module & Menu Playbook

Tài liệu này giúp team hiểu nhanh:

- Mỗi **module** trong monorepo dùng để làm gì.
- Mỗi **menu item** trên UI có mục đích gì, đang ở trạng thái nào.
- Cách **follow luồng sử dụng** từ kết nối repository → review → theo dõi lịch sử.
- Bộ tiêu chuẩn vận hành tham chiếu từ các ứng dụng AI code review phổ biến.

---

## 1) Bức tranh tổng quan

### 1.1 Mục tiêu sản phẩm

Nền tảng tập trung vào 3 nhóm giá trị chính:

1. **Tập trung review workflow** vào một workspace duy nhất.
2. **Tự động hóa** một phần phân tích PR bằng AI + pipeline.
3. **Quan sát & truy vết** chất lượng review theo thời gian.

### 1.2 Runtime architecture (current)

- `frontend/angular-app`: giao diện workspace cho kỹ sư/reviewer.
- `backend` (FastAPI): API, nghiệp vụ, dữ liệu.
- `ai-agent-engine`: agent loop, workflow graph, tools registry, memory.
- `worker`: xử lý nền cho các tác vụ async.
- `postgres` + `redis`: lưu trữ & state/queue.

---

## 2) Module map (monorepo)

| Module                                       | Vai trò                                         | Khi nào dùng                                    | Ghi chú                                        |
| -------------------------------------------- | ----------------------------------------------- | ----------------------------------------------- | ---------------------------------------------- |
| `frontend/angular-app`                       | Workspace UI cho repos, PRs, findings, pipeline | Dev/reviewer thao tác hằng ngày                 | Menu trái + chat dock là entrypoint chính      |
| `backend`                                    | API contract + orchestration                    | Khi cần sync provider, lưu run, expose metrics  | Điểm nối với integrations/engine               |
| `ai-agent-engine`                            | Core AI execution (loop/workflow/tools/memory)  | Khi chạy review pipeline hoặc mở rộng rule/tool | Thiết kế dạng package độc lập để scale riêng   |
| `integrations/github`, `integrations/gitlab` | Adapter kết nối SCM providers                   | Connect repo, sync PR data                      | Nên giữ interface thống nhất provider-agnostic |
| `infrastructure`                             | Dockerfiles, postgres init, redis config        | Local/dev/provision runtime chuẩn               | Dùng để giảm mismatch môi trường               |
| `docs`                                       | Tài liệu kỹ thuật, kế hoạch, vận hành           | Onboarding, handover, chuẩn hóa process         | Nên cập nhật cùng feature lớn                  |

---

## 3) Menu map – mục đích từng item

Nguồn map theo `frontend/angular-app/src/app/app.component.ts` và routes hiện tại.

### 3.1 SYSTEM

| Menu           | Route             | Trạng thái | Mục đích                                                                |
| -------------- | ----------------- | ---------- | ----------------------------------------------------------------------- |
| Overview       | `/dashboard`      | Active     | Dashboard tổng quan hoạt động review, cảnh báo gần nhất, top repository |
| Repositories   | `/repositories`   | Active     | Kết nối/quản lý repository, filter, xem detail, ngắt kết nối            |
| Pull Requests  | `/pull-requests`  | Active     | Danh sách PR + latest test run + kết quả pass/fail/warn/skip            |
| Code Reviews   | `/code-reviews`   | Active     | Workspace triage findings + chạy review + xem execution logs            |
| Review History | `/review-history` | Active     | Lịch sử các review run, trạng thái và metadata thời gian                |

### 3.2 AI ENGINE

| Menu               | Route               | Trạng thái  | Mục đích                                                         |
| ------------------ | ------------------- | ----------- | ---------------------------------------------------------------- |
| Review Pipeline    | `/review-pipeline`  | Active      | Thiết kế node-based workflow, chạy pipeline, xem execution panel |
| Dependency Graph   | `/dependency-graph` | Coming soon | Trực quan hóa phụ thuộc code/service (chờ backend graph API)     |
| Knowledge & Memory | `/knowledge-memory` | Coming soon | Quản lý memory theo repo/review context                          |
| Tools & Rules      | `/tools-rules`      | Coming soon | Quản trị tool registry, policy/rule validation                   |

### 3.3 OBSERVABILITY

| Menu          | Route          | Trạng thái  | Mục đích                                              |
| ------------- | -------------- | ----------- | ----------------------------------------------------- |
| Traces & Logs | `/traces-logs` | Coming soon | Traces/telemetry cho pipeline và API execution        |
| Usage & Cost  | `/usage-cost`  | Coming soon | Theo dõi token/model usage và chi phí                 |
| Evaluations   | `/evaluations` | Coming soon | Đánh giá chất lượng review theo benchmark dataset/run |
| Model Arena   | `/model-arena` | Coming soon | So sánh model theo tác vụ review                      |

### 3.4 SETUP

| Menu        | Route          | Trạng thái     | Mục đích                                           |
| ----------- | -------------- | -------------- | -------------------------------------------------- |
| Models      | `/models`      | Coming soon    | Cấu hình model/provider                            |
| Connections | `/connections` | Coming soon    | Quản lý kết nối GitHub/GitLab                      |
| Settings    | `/settings`    | Active (basic) | Nơi cấu hình global workspace (hiện đang skeleton) |

---

## 4) Follow flow như thế nào (theo nghiệp vụ)

### 4.1 Luồng chuẩn cho team mới onboard

1. Vào **Repositories** để connect repo nguồn.
2. Mở **Pull Requests** để sync và chọn PR cần theo dõi.
3. Vào **Code Reviews** để chạy review và triage findings.
4. Nếu cần tùy biến workflow, vào **Review Pipeline** để chỉnh node/edge.
5. Theo dõi xu hướng qua **Review History** và **Overview**.

### 4.2 Luồng chuẩn cho reviewer hằng ngày

1. `Pull Requests` → lọc theo `Open`, `Author`, `Most Failed`.
2. Chọn PR có fail/warn cao.
3. `Code Reviews` → filter severity `CRITICAL/WARNING`, xử lý finding.
4. Mark resolved/reopen cho từng finding.
5. `Review History` → kiểm tra run mới nhất đã ổn định chưa.

### 4.3 Luồng chuẩn cho platform/AI engineer

1. `Review Pipeline` → cập nhật node config, sequencing.
2. Chạy pipeline và đọc execution panel/logs.
3. Đối chiếu kết quả trên `Code Reviews` + `Overview`.
4. (Khi có) dùng `Traces & Logs`, `Usage & Cost`, `Evaluations` để tuning.

---

## 5) Chuẩn tài liệu tham chiếu từ các sản phẩm AI review phổ biến

Để tài liệu “chuẩn” và dễ scale, có thể tham chiếu cách tổ chức từ các sản phẩm/nhóm giải pháp sau:

- **PR-native review experience** (ví dụ nhóm công cụ review trực tiếp trên PR):
  - Ưu tiên context theo diff/commit, comment có actionable patch.
  - Tập trung vào “developer feedback loop time”.
- **Static/code quality analyzers**:
  - Chuẩn hóa severity taxonomy (`critical`, `warning`, `suggestion`).
  - Quản trị rules rõ ràng, có baseline và chất lượng theo trend.
- **Security-focused scanners**:
  - Tách findings bảo mật và findings chất lượng mã.
  - Bắt buộc tracking trạng thái remediation.

### 5.1 Template tài liệu chuẩn nên có

Mỗi module/menu nên có đủ các trường sau:

1. **Purpose**: màn này giải quyết vấn đề gì?
2. **Primary user**: ai dùng chính (reviewer, tech lead, platform engineer)?
3. **Inputs**: dữ liệu đầu vào từ đâu (PR events, test run, logs, model output)?
4. **Outputs**: dữ liệu/decision đầu ra là gì?
5. **SLO/KPI**: đo bằng chỉ số nào?
6. **Failure modes**: nếu lỗi thì lỗi kiểu gì, fallback ra sao?

### 5.2 KPI gợi ý cho AI review platform

- Median time từ PR update → review result.
- Tỉ lệ findings được resolve trong 24h/72h.
- Precision cảm nhận (feedback dev) theo severity.
- Tỉ lệ false-positive theo module/rule.
- Cost per reviewed PR theo model/provider.

---

## 6) Mapping nhanh giữa UI và backend/engine (đề xuất)

> Mục này là chuẩn hóa naming để team align nhanh khi mở rộng API/engine.

- `repositories.*` → quản lý provider repo, metadata, health state.
- `pull_requests.*` → snapshot PR + latest runs.
- `reviews.*` → findings, statuses, review actions.
- `pipeline.*` → node graph config, execution state, run history.
- `observability.*` → traces, costs, evaluations.

---

## 7) Gợi ý triển khai phase kế tiếp

1. Mở `Connections` thành trang active (không còn placeholder) để gom connect/disconnect account.
2. Tách `Code Reviews` thành 2 tab: **Findings** và **Execution** để reviewer dễ focus.
3. Bổ sung deep-link:
   - từ `Pull Requests` → mở trực tiếp `Code Reviews` theo PR.
   - từ `Overview Alerts` → mở đúng finding list đã lọc.
4. Chuẩn hóa event tracking cho 4 hành động: sync, run review, resolve finding, rerun.

---

## 8) Lưu ý về nguồn tham chiếu ngoài workspace

Bạn có nhắc đến file `.../waku/ops/static/index.html`. Trong workspace hiện tại, file này không truy cập trực tiếp được bởi giới hạn phạm vi dự án. Vì vậy tài liệu trên được tổng hợp từ:

- Cấu trúc code và routes của dự án hiện tại.
- Layout/menu thể hiện trên UI screenshot.

Nếu bạn muốn, có thể copy nội dung HTML đó vào `docs/` của repo này để mình merge tiếp thành phiên bản playbook v2 (so sánh side-by-side và đề xuất unify IA/menu).
