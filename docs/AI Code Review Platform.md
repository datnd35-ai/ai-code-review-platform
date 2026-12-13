# Tóm tắt AI Engine – AI Code Review Platform

Tài liệu tập trung giải thích cách xây dựng **AI Engine** – bộ phận chịu trách nhiệm phân tích Pull Request (PR), tìm lỗi trong source code và tạo báo cáo Code Review.

## 1. Tổng quan kiến trúc

AI Engine không đơn giản là gửi code cho LLM rồi nhận kết quả. Đây là một hệ thống gồm nhiều thành phần phối hợp với nhau.

### High-Level Architecture

```mermaid
flowchart TD
    A["Pull Request Input<br/>PR Metadata · Commits · Code Diff"]
    B["Context Builder<br/>Thu thập và chọn lọc dữ liệu"]
    C["Agent Loop"]
    D["LLM<br/>Reasoning"]
    E["Tools<br/>Actions"]
    F["Memory<br/>Context"]
    G["Result Validator<br/>Kiểm tra tính hợp lệ và bằng chứng"]
    H["Structured Review Report<br/>Findings · Severity · Code Location · Suggested Fix"]

    A --> B
    B --> C
    C <--> D
    C <--> E
    C <--> F
    C --> G
    G --> H
```

Agent có thể gọi tools, nhận kết quả, cập nhật context và tiếp tục suy luận cho đến khi hoàn thành nhiệm vụ.

## 2. Các module quan trọng

Tài liệu chia hệ thống thành 9 module chính:

| Module             | Vai trò             | Câu hỏi cần trả lời                 |
| ------------------ | ------------------- | ----------------------------------- |
| Review Pipeline    | Điều phối quy trình | AI chạy theo quy trình nào?         |
| Agent Loop         | Điều khiển AI       | AI suy luận và hành động ra sao?    |
| Tool Registry      | Quản lý tools       | AI được sử dụng công cụ nào?        |
| Tools & Rules      | Công cụ và quy tắc  | AI có thể làm gì, phải tuân thủ gì? |
| Knowledge & Memory | Lưu kiến thức       | AI cần nhớ những gì?                |
| Dependency Graph   | Quan hệ code        | Các module phụ thuộc nhau thế nào?  |
| Execution Trace    | Theo dõi thực thi   | AI đã thực hiện những gì?           |
| Evaluations        | Đánh giá AI         | AI review tốt đến đâu?              |
| Model Arena        | So sánh LLM         | Model nào phù hợp nhất?             |

Ngoài ra có hai thành phần hỗ trợ quan trọng:

- **Context Builder:** Chuẩn bị dữ liệu đầu vào.
- **Result Validator:** Kiểm tra kết quả đầu ra.

## 3. Hiểu 5 thành phần cốt lõi

### 3.1. Review Pipeline – Quy trình

Quản lý các bước từ khi nhận PR đến khi lưu kết quả.

```mermaid
flowchart LR
    A["Fetch PR"] --> B["Fetch Diff"]
    B --> C["Parse Diff"]
    C --> D["Build Context"]
    D --> E["AI Analysis"]
    E --> F["Validate"]
    F --> G["Save Report"]
```

### 3.2. Agent Loop – Bộ não AI

Cho phép AI thực hiện nhiều vòng suy luận và gọi tools.

Ví dụ:

1. LLM phát hiện một function có thể trả về `null`.
2. Agent gọi `search_symbol` để tìm nơi sử dụng.
3. Tiếp tục gọi `read_file` để đọc controller.
4. Phân tích context và xác định lỗi.
5. Trả về finding.

```mermaid
flowchart TD
    A["Receive Task"] --> B["Send Context to LLM"]
    B --> C{"LLM requests tool?"}
    C -->|Yes| D["Execute Tool"]
    D --> E["Append Tool Result"]
    E --> B
    C -->|No| F["Return Final Result"]
```

### 3.3. Tool Registry – Quản lý công cụ

Đăng ký các công cụ mà Agent có thể sử dụng.

Ví dụ:

| Category      | Tools                                  |
| ------------- | -------------------------------------- |
| GitHub        | `get_pull_request`, `get_file_content` |
| Code Analysis | `search_symbol`, `find_references`     |
| Security      | `scan_secrets`, `detect_sql_injection` |
| Testing       | `run_unit_tests`, `run_linter`         |

### 3.4. Context Builder – Chuẩn bị dữ liệu

Thu thập và chọn lọc dữ liệu cần thiết trước khi gửi cho LLM.

Các dữ liệu cần thu thập:

- PR Metadata.
- Changed Files.
- Code Diff.
- Related Source Files.
- Project Guidelines.
- Relevant Dependencies.

**Mục tiêu:** Gửi đúng dữ liệu cho LLM, tránh gửi toàn bộ repository gây tốn token và chi phí.

### 3.5. Result Validator – Kiểm tra kết quả

Kiểm tra kết quả do Agent tạo ra trước khi lưu vào hệ thống.

Các tiêu chí:

- JSON đúng schema.
- File tồn tại.
- Line number hợp lệ.
- Finding có bằng chứng.
- Severity hợp lệ.
- Suggested Fix đúng định dạng.

## 4. Các thành phần nâng cao

### 4.1. Knowledge & Memory

Lưu coding conventions, architecture decisions, review feedback và project guidelines để AI sử dụng giữa các lần review.

**Tham khảo:**

- [OpenDeepWiki – Automatic Repository Documentation](https://github.com/OpenDeepWiki/OpenDeepWiki)

### 4.2. Dependency Graph

Biểu diễn quan hệ giữa module, class, function và service. Giúp AI phân tích impact khi code thay đổi.

**Tham khảo:**

- [Building a Brilliant AI Copilot: Using Knowledge Graphs as a Codebase](https://medium.com/)

### 4.3. Execution Trace

Theo dõi từng bước thực thi, tool calls, LLM requests, latency, token usage và lỗi.

**Tham khảo:**

- [Honeycomb – AI Agent Observability](https://www.honeycomb.io/)

### 4.4. Evaluations

Đánh giá chất lượng AI thông qua các chỉ số:

| Metric         | Ý nghĩa                          |
| -------------- | -------------------------------- |
| Precision      | Tỷ lệ finding chính xác          |
| Recall         | Tỷ lệ bug thực tế được phát hiện |
| False Positive | Cảnh báo lỗi không tồn tại       |
| False Negative | Bug thực tế bị bỏ sót            |
| Latency        | Thời gian xử lý                  |
| Cost           | Chi phí mỗi lần review           |

### 4.5. Model Arena

So sánh GPT, Claude, Gemini, DeepSeek trên cùng bộ PR để lựa chọn model phù hợp.

Các tiêu chí so sánh:

- Finding Accuracy.
- Precision & Recall.
- Response Latency.
- Token Usage.
- Cost per Review.

## 5. Roadmap triển khai

Không nên xây dựng toàn bộ ngay từ đầu.

### Phase 1 – Core Agent

**Priority: P1**

- [ ] Context Builder
- [ ] LLM Provider
- [ ] Agent Loop
- [ ] Tool Registry
- [ ] Code Analysis Tools
- [ ] Result Validator

**Deliverable:** AI review được PR thực tế và trả về findings có căn cứ.

### Phase 2 – Advanced Agent

**Priority: P2**

- [ ] Review Workflow Graph
- [ ] Rules Management
- [ ] Knowledge & Memory
- [ ] Dependency Graph
- [ ] Execution Trace

**Deliverable:** AI hiểu project sâu hơn và có khả năng truy vết.

### Phase 3 – AI Optimization

**Priority: P3**

- [ ] Evaluation Framework
- [ ] Model Arena
- [ ] Usage & Cost
- [ ] Model Selection
- [ ] Quality Benchmark

**Deliverable:** Đo lường và tối ưu chất lượng, chi phí AI.

## 6. Cấu trúc source code

Đề xuất sử dụng Python + FastAPI, chia thành các package:

```text
ai-agent-engine/
├── core/
│   ├── agent/
│   ├── llm/
│   └── execution/
│
├── pipeline/
│   └── nodes/
│
├── tools/
│   ├── registry.py
│   ├── github/
│   ├── code_analysis/
│   └── security/
│
├── rules/
├── context/
├── memory/
├── dependency_graph/
├── observability/
├── evaluation/
└── validators/
```

Không cần tạo toàn bộ package ngay từ đầu. Chỉ triển khai những gì phục vụ MVP.

## 7. Những kiến thức cần tập trung học

Theo tài liệu, có 5 chủ đề quan trọng nhất:

1. **Agent Loop:** Làm thế nào để biến LLM thành Agent có khả năng thực hiện nhiều hành động?
2. **Tool Calling:** Làm thế nào để Agent sử dụng công cụ có kiểm soát?
3. **Context Engineering:** Làm thế nào cung cấp đúng dữ liệu cho LLM?
4. **Workflow Orchestration:** Làm thế nào quản lý quy trình AI nhiều bước?
5. **Evaluation:** Làm thế nào chứng minh AI thực sự phát hiện được bug?

## 8. Kết luận – Nên nhớ điều gì?

Có thể hiểu toàn bộ AI Engine bằng 5 thành phần:

| Thành phần       | Hình dung                           |
| ---------------- | ----------------------------------- |
| Pipeline         | Quy trình làm việc                  |
| Agent            | Kỹ sư AI                            |
| Tools            | Bộ công cụ của kỹ sư                |
| Context & Memory | Tài liệu và kiến thức của kỹ sư     |
| Evaluation       | Người đánh giá chất lượng công việc |

### Thứ tự học và implement đề xuất

```mermaid
flowchart TD
    A["Context Builder"] --> B["LLM Provider"]
    B --> C["Agent Loop"]
    C --> D["Tool Registry"]
    D --> E["Result Validator"]
    E --> F["Review Pipeline"]
    F --> G["Knowledge & Memory"]
    G --> H["Dependency Graph"]
    H --> I["Evaluation"]
```

### Lời khuyên khi xây dựng MVP

Đặc biệt, với MVP AI Code Review Platform, đừng vội xây dựng Multi-Agent hay Vector Database.

Hãy bắt đầu bằng:

- Một Agent đơn giản.
- Một LLM Provider.
- Một vài tools hữu ích.
- Một Context Builder.
- Một Result Validator.
- Một PR thực tế để kiểm chứng.

**Đó là nền tảng quan trọng nhất để phát triển AI Code Review Platform thành một sản phẩm có khả năng mở rộng.**
