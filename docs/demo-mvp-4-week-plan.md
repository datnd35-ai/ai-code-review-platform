# AI Code Review Platform – Demo MVP trong 4 tuần

## Mục tiêu

Xây dựng một **Demo MVP trong 4 tuần** cho luồng nghiệp vụ hoàn chỉnh:

**Connect GitHub Repository → Select Pull Request → AI phân tích code → Hiển thị kết quả review trên giao diện**.

> Mục tiêu của bản MVP là thể hiện kiến trúc hệ thống, năng lực AI Agent và khả năng giải quyết vấn đề thực tế; không nhắm tới việc tái tạo một nền tảng DevOps full-feature như OneDev.

---

## 1) Phạm vi Demo MVP

### Luồng nghiệp vụ chính

1. **Connect GitHub**  
   Người dùng đăng nhập và kết nối GitHub Repository.
2. **Select Pull Request**  
   Lấy danh sách PR, commit và code diff.
3. **AI Code Analysis**  
   AI phân tích lỗi logic, security, code quality và performance.
4. **Review Report**  
   Hiển thị findings, severity, file, dòng code và đề xuất sửa.
5. **Review History**  
   Lưu lịch sử các lần review để xem lại.

### Tính năng theo ưu tiên

| Module              | Tính năng trong Demo     | Ưu tiên |
| ------------------- | ------------------------ | ------- |
| Authentication      | Đăng nhập                | P1      |
| GitHub Integration  | Kết nối repository       | P1      |
| Pull Request        | Danh sách PR, xem diff   | P1      |
| AI Review Engine    | Phân tích code bằng LLM  | P1      |
| Review Findings     | Hiển thị lỗi và severity | P1      |
| Review Summary      | Tổng hợp kết quả         | P1      |
| Review History      | Lịch sử review           | P2      |
| AI Fix Suggestion   | Đề xuất code sửa         | P2      |
| Post GitHub Comment | Đăng comment lên PR      | P3      |

**Nguyên tắc MVP:** Chưa cần auto-fix, auto-commit hay auto-merge PR trong phiên bản đầu.

---

## 2) Kiến trúc hệ thống

Công nghệ đề xuất:

- **Frontend:** Angular
- **Backend:** Python + FastAPI
- **Database:** PostgreSQL

### High-level Architecture

- **Angular Frontend**
  - Dashboard
  - Repository
  - Pull Request
  - Review Report
- **FastAPI Backend**
  - Authentication
  - GitHub Integration
  - Review Management
- **AI Review Engine**
  - LLM Reasoning
  - Agent Loop Orchestration
  - Security Review
  - Code Analysis (Quality & Logic)
- **PostgreSQL**
  - Users, PRs, Reports
- **GitHub API**
  - Repos, PRs, Diffs

---

## 3) Thiết kế AI Review Engine

Không gửi toàn bộ repository cho LLM; tập trung vào **PR diff pipeline**.

```text
Pull Request
     |
     v
Fetch PR Metadata & Diff
     |
     v
Diff Parser
     |
     v
File Classification
     |
     v
Context Builder
     |
     v
AI Review Agent
     |
     +------------------+
     |        |         |
     v        v         v
  Logic   Security   Quality
  Review   Review    Review
     |        |         |
     +--------+---------+
              |
              v
       Result Validator
              |
              v
       Structured Report
              |
              v
        Angular Dashboard
```

### Nhóm lỗi AI cần phát hiện

| Nhóm           | Ví dụ                                           |
| -------------- | ----------------------------------------------- |
| Logic Bug      | Null pointer, sai điều kiện, sai business logic |
| Security       | SQL Injection, XSS, hardcoded secrets           |
| Performance    | N+1 queries, unnecessary loops                  |
| Code Quality   | Duplicate code, complex functions               |
| Best Practices | Naming convention, error handling               |

### Structured Output Schema (ví dụ)

```json
{
  "file": "src/services/user.service.ts",
  "line": 42,
  "severity": "HIGH",
  "category": "SECURITY",
  "title": "Potential SQL Injection",
  "description": "User input is directly included in SQL query.",
  "recommendation": "Use parameterized queries.",
  "suggested_fix": "..."
}
```

### Yêu cầu bắt buộc cho backend validator

- Validate JSON theo schema đã định nghĩa.
- Kiểm tra `file` và `line` phải tồn tại trong PR diff.
- Loại bỏ findings không có căn cứ (hallucinated findings).

---

## 4) Kế hoạch triển khai 4 tuần (2–3 giờ/ngày)

### Week 1 – Foundation (P1)

**Mục tiêu:** Khởi tạo nền tảng và kết nối GitHub.

- Tạo GitHub repository cho dự án.
- Khởi tạo Angular app.
- Khởi tạo FastAPI app.
- Setup PostgreSQL + Docker Compose.
- Thiết kế schema database ban đầu.
- Tích hợp GitHub OAuth/GitHub App.
- Lấy danh sách repositories và pull requests.

**Deliverable:** Kết nối GitHub và xem được danh sách PR.

### Week 2 – AI Review Engine (P1)

**Mục tiêu:** Hoàn thiện khả năng phân tích code.

- Lấy PR diff từ GitHub API.
- Xây dựng Diff Parser.
- Xây dựng Context Builder.
- Tích hợp LLM API.
- Thiết kế Review Prompt.
- Xây dựng AI Review Engine.
- Validate structured JSON response.
- Lưu review results vào PostgreSQL.

**Deliverable:** Nhập một PR và nhận được báo cáo AI Code Review.

### Week 3 – Frontend & Integration (P1)

**Mục tiêu:** Hoàn thiện trải nghiệm người dùng.

- Dashboard tổng quan.
- Repository management.
- Pull request list + detail.
- Code diff viewer.
- Review summary.
- Findings list + severity.
- Finding detail + suggested fix.
- Kết nối toàn bộ API frontend/backend.

**Deliverable:** Người dùng thao tác end-to-end qua giao diện.

### Week 4 – Testing & Demo (P1)

**Mục tiêu:** Đưa sản phẩm về trạng thái sẵn sàng trình diễn.

- Chuẩn bị repository mẫu có bug.
- Test từng nhóm lỗi.
- Đánh giá độ chính xác findings.
- Xử lý API errors và LLM timeout.
- Bổ sung loading/error states.
- Dockerize toàn bộ ứng dụng.
- Hoàn thiện README + architecture docs.
- Quay video demo.

**Deliverable:** Demo chạy được với dữ liệu thực tế, trình bày được kiến trúc và luồng nghiệp vụ.

---

## 5) Đề xuất cấu trúc monorepo

```text
ai-code-review-platform/
│
├── frontend/
│   └── angular-app/
│       ├── src/app/
│       │   ├── core/
│       │   ├── shared/
│       │   └── features/
│       │       ├── dashboard/
│       │       ├── repositories/
│       │       ├── pull-requests/
│       │       └── code-review/
│       └── package.json
│
├── backend/
│   └── app/
│       ├── api/
│       ├── core/
│       ├── integrations/
│       │   └── github/
│       ├── modules/
│       │   ├── repositories/
│       │   ├── pull_requests/
│       │   └── reviews/
│       ├── ai/
│       │   ├── agents/
│       │   ├── prompts/
│       │   ├── analyzers/
│       │   └── validators/
│       ├── database/
│       └── main.py
│
├── infrastructure/
│   └── docker-compose.yml
│
├── docs/
│   ├── architecture.md
│   ├── database-design.md
│   ├── api-design.md
│   └── demo-scenarios.md
│
└── README.md
```

---

## 6) Database schema khởi đầu

| Table           | Mục đích                    |
| --------------- | --------------------------- |
| users           | Người dùng                  |
| github_accounts | Tài khoản GitHub đã kết nối |
| repositories    | Repository được quản lý     |
| pull_requests   | Thông tin Pull Request      |
| code_reviews    | Lịch sử review              |
| review_findings | Các lỗi AI phát hiện        |
| review_comments | Comment và đề xuất sửa      |

> Có thể bổ sung về sau: Agent execution trace, token usage, model config, review feedback.

---

## 7) UI cần có cho demo

1. **Dashboard**: Tổng số PR, reviews, issues, code quality.
2. **Repositories**: Danh sách repositories đã kết nối.
3. **Pull Requests**: Danh sách PR và trạng thái review.
4. **AI Review Report**: Findings, severity, code location, suggested fixes.

---

## 8) Kịch bản trình diễn đề xuất

1. Đăng nhập vào AI Code Review Platform.
2. Kết nối GitHub Repository.
3. Chọn một Pull Request có sẵn.
4. Nhấn **Start AI Review**.
5. Hệ thống lấy diff và phân tích.
6. Hiển thị tiến trình review.
7. Hiển thị tổng kết: Critical / High / Medium / Low.
8. Chọn một finding để xem code issue.
9. Xem giải thích và đề xuất sửa.
10. Mở GitHub để đối chiếu finding với code thực tế.

---

## 9) Những gì chưa nên làm trong MVP

| Không làm ở giai đoạn đầu  | Lý do                            |
| -------------------------- | -------------------------------- |
| Multi-agent phức tạp       | Tốn thời gian và chi phí LLM     |
| Tự động sửa và commit code | Tăng rủi ro và độ phức tạp       |
| Hỗ trợ GitLab, Bitbucket   | Chỉ cần GitHub trước             |
| Fine-tune LLM              | Chưa có dataset đánh giá phù hợp |
| RAG toàn bộ codebase       | Chưa cần thiết với demo PR diff  |
| Multi-tenant enterprise    | Chưa cần ở MVP                   |

**Lưu ý kiến trúc:** Có thể tham khảo Waku Agent (Agent Loop, Tool Registry, Memory, Execution Trace), nhưng nên bắt đầu từ workflow đơn giản, có kiểm chứng rõ ràng trước khi mở rộng multi-agent.

---

## 10) MVP Acceptance Criteria

- Kết nối được ít nhất một GitHub Repository.
- Lấy được danh sách Pull Requests.
- Đọc và phân tích được PR diff.
- AI phát hiện được lỗi thật trong code mẫu.
- Mỗi finding có: file, line, severity, explanation.
- Có suggested fix.
- Lưu và xem lại lịch sử review.
- Demo end-to-end không cần thao tác thủ công ở backend.

---

## 11) Ưu tiên triển khai khuyến nghị

1. **GitHub Integration** – có dữ liệu PR thực tế.
2. **AI Review Engine** – core value của sản phẩm.
3. **Angular Dashboard** – biến kết quả AI thành trải nghiệm demo trực quan.

> Không nên đầu tư quá nhiều UI trước khi AI Review Engine hoạt động ổn định.

---

## 12) Gợi ý bước tiếp theo

Có thể tách kế hoạch này thành **Project Tracker** theo cấu trúc:

- Epic → Feature → Task → Subtask
- Priority (P1/P2/P3)
- Estimate
- Acceptance Criteria
- Definition of Done

Tài liệu này phù hợp để import vào Notion hoặc GitHub Projects.
