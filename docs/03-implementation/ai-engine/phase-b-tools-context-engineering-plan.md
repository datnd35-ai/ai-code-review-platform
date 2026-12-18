# Phase B – Công cụ (Tools) + Kỹ thuật xây dựng ngữ cảnh (Context Engineering)

> **Thời gian:** Tuần 2  
> **Phạm vi:** `ai-agent-engine`  
> **Trạng thái:** Đã lên kế hoạch (Planned)  
> **Phụ thuộc:** Phase A – Core AI

## 1. Mục tiêu

Nâng cấp Review Agent từ một lần gọi LLM chủ yếu dựa trên diff thành một Agent có khả năng sử dụng công cụ (Tools), chủ động kiểm tra mã nguồn và các bài kiểm thử trong repository khi cần, từ đó đưa ra các phát hiện (Findings) có căn cứ và có thể xác minh.

**Kết quả mong đợi:** Findings có cơ sở vững chắc hơn, giảm các giả định thiếu căn cứ và kiểm soát tốt hơn việc sử dụng context/token.

## 2. Trạng thái hiện tại (Current Baseline)

Phase A cung cấp nền tảng ban đầu:

- Abstraction cho LLM Provider và OpenAI Provider
- ReviewAgent và các prompt cho Logic, Security và Quality
- Structured Review Output và ReviewValidator
- AgentLoop / AgentRunner / Review Workflow
- Khung cơ bản (Skeleton) của ToolRegistry và ToolExecutor

Trước khi triển khai, cần xác nhận chính xác các interface trong source code hiện tại. Mở rộng các module đã có thay vì tạo bản sao hoặc thay thế contract của provider/message hiện tại.

## 3. Các công cụ MVP (MVP Tools)

### 3.1 `get_file_content`

Đọc nội dung một file trong repository hoặc một phạm vi dòng được giới hạn.

**Input**

- `file_path` (bắt buộc)
- `start_line` / `end_line` (tùy chọn)

**Output**

- Đường dẫn tương đối đã được chuẩn hóa trong repository
- Phạm vi dòng được yêu cầu
- Nội dung file
- Tổng số dòng / chỉ báo nội dung bị cắt bớt (truncation indicator)

**Các biện pháp bảo vệ (Guardrails)**

- Phân giải đường dẫn dựa trên repository root; từ chối path traversal và đường dẫn tuyệt đối.
- Chặn các file chứa secret/config theo policy (ví dụ `.env`, file chứa credentials).
- Giới hạn số dòng, số byte, thời gian thực thi và số token trả về.
- Trả về lỗi có cấu trúc (structured errors); không để lộ đường dẫn filesystem của host.

### 3.2 `search_symbol`

Tìm các vị trí xuất hiện hoặc định nghĩa của một function, class, method hoặc variable.

**Input**

- `symbol` (bắt buộc)
- `symbol_type` (tùy chọn)
- Phạm vi file/path tùy chọn

**Output**

- Đường dẫn file chứa kết quả, số dòng, loại kết quả khớp (match kind) và đoạn mã giới hạn (bounded snippet)
- Số lượng kết quả và metadata về việc cắt bớt kết quả

**Triển khai MVP:** sử dụng ripgrep hoặc cơ chế tìm kiếm văn bản có kiểm soát với giới hạn đầu ra. Việc phân giải dựa trên AST/LSP có thể được bổ sung ở giai đoạn sau; cần phân biệt kết quả khớp văn bản với định nghĩa đã được xác nhận.

### 3.3 `find_related_tests`

Tìm các bài kiểm thử có khả năng liên quan đến file hoặc symbol đã thay đổi.

**Input**

- `file_path` (bắt buộc)
- `symbol` (tùy chọn)

**Chiến lược tìm kiếm**

1. Khớp với tên file test theo quy ước (`*.spec.*`, `*.test.*`).
2. Tìm kiếm trong các thư mục test dựa trên tên gốc của file đã thay đổi.
3. Tìm nội dung test có chứa symbol.
4. Xếp hạng và trả về một số lượng nhỏ các đoạn code liên quan.

**Output**

- Đường dẫn test, tên test/đoạn code, lý do khớp và metadata về việc cắt bớt kết quả

Không được khẳng định rằng một test không tồn tại cho đến khi phạm vi tìm kiếm repository được cấu hình đã được kiểm tra.

## 4. Kỹ thuật xây dựng ngữ cảnh (Context Engineering)

### 4.1 Phân tích Diff (Diff Parsing)

Phân tích unified diff thành các bản ghi file và hunk:

- Đường dẫn file tương đối trong repository
- Loại thay đổi (added / modified / deleted / renamed)
- Phạm vi hunk của dòng cũ/mới
- Các dòng được thêm và bị xóa
- Nội dung hunk có giới hạn

Giữ lại mapping số dòng để các Findings có thể truy ngược về PR diff.

### 4.2 Lựa chọn ngữ cảnh liên quan có chọn lọc (Selective Related Context)

Thu thập context theo từng giai đoạn:

1. Các dòng thay đổi và hunk chứa chúng (ưu tiên cao nhất)
2. Function/class bao quanh và đoạn code lân cận
3. Các symbol/import được tham chiếu trực tiếp
4. Các test liên quan
5. Context bổ sung từ caller/dependency chỉ khi cần thiết

Chấm điểm context theo mức độ liên quan, loại bỏ nội dung trùng lặp và bổ sung các mục cho đến khi đạt giới hạn context budget. Tránh tải toàn bộ file hoặc nội dung toàn repository theo mặc định.

### 4.3 Giới hạn Token (Token Budget)

Dành trước ngân sách token cho system instructions, PR metadata, diff, lịch sử gọi tool và output cuối cùng. Phần ngân sách còn lại được phân bổ cho related context.

Theo dõi:

- Số token ước tính của mỗi context item
- Nguồn/path và phạm vi dòng
- Điểm liên quan (relevance score)
- Lý do đưa context vào
- Lý do nội dung bị cắt bớt hoặc loại bỏ

Sử dụng bộ đếm token của provider nếu có; nếu không, sử dụng phương pháp ước tính đã được ghi rõ và xem kết quả là số liệu ước tính.

## 5. AgentLoop nhiều vòng (Multi-round AgentLoop)

```mermaid
sequenceDiagram
    participant W as Review Workflow
    participant C as ContextBuilder
    participant A as AgentLoop
    participant L as LLM Provider
    participant T as ToolExecutor
    participant R as Repository

    W->>C: PR metadata + unified diff
    C-->>W: Diff context + selected related context
    W->>A: Review task + tool definitions
    A->>L: Messages + available tools
    L-->>A: Tool call hoặc final structured review
    A->>T: Validate và thực thi tool call
    T->>R: Đọc / tìm kiếm repository
    R-->>T: Kết quả có giới hạn
    T-->>A: Tool result + call id
    A->>L: Thêm tool result vào conversation
    L-->>A: Tool call tiếp theo hoặc final result
    A-->>W: Final review hoặc controlled failure
```

**Yêu cầu đối với vòng lặp:**

- Bảo toàn assistant/tool messages tương thích với provider và các tool-call ID.
- Validate tên tool và arguments trước khi thực thi.
- Thêm kết quả tool vào conversation và tiếp tục lượt xử lý của LLM.
- Hỗ trợ nhiều tool call trong cùng một response nếu contract của provider cho phép.
- Dừng khi có final answer, đạt giới hạn iteration, giới hạn tool call, timeout hoặc cancellation.
- Trả về trạng thái limit/error có cấu trúc; không được âm thầm xem một response chưa hoàn tất là một review thành công.

**Các giới hạn có thể cấu hình được đề xuất cho giai đoạn kiểm thử ban đầu:** 5 LLM iterations, tổng cộng 10 tool calls, đầu ra mỗi tool được giới hạn. Điều chỉnh dựa trên dữ liệu đánh giá thay vì xem các giá trị này là mặc định cố định lâu dài.

## 6. Các file dự kiến cần thay đổi hoặc bổ sung

> Các đường dẫn được đề xuất; cần xác minh layout và naming hiện tại của package trước khi tạo file.

| File                             | Thay đổi      | Trách nhiệm                                                      |
| -------------------------------- | ------------- | ---------------------------------------------------------------- |
| `context/context_builder.py`     | Cập nhật      | Điều phối diff + related context được lựa chọn                   |
| `context/diff_parser.py`         | Thêm          | Phân tích file/hunk và bảo toàn line mapping                     |
| `context/context_selector.py`    | Thêm          | Xếp hạng, loại trùng và lựa chọn related context                 |
| `context/token_budget.py`        | Thêm          | Ước tính/phân bổ context token budget                            |
| `tools/registry.py`              | Cập nhật      | Đăng ký definitions và handlers cho MVP tools                    |
| `tools/executor.py`              | Cập nhật      | Validate và thực thi tool calls với limits/errors                |
| `tools/get_file_content.py`      | Thêm          | Đọc file repository an toàn, có giới hạn                         |
| `tools/search_symbol.py`         | Thêm          | Tìm kiếm symbol có giới hạn                                      |
| `tools/find_related_tests.py`    | Thêm          | Phát hiện test liên quan                                         |
| `harness/agent_loop.py`          | Cập nhật      | Điều phối LLM/tool nhiều vòng                                    |
| `harness/agent_state.py`         | Cập nhật/Thêm | Lưu messages, iteration và tool-call state                       |
| `agents/review_agent.py`         | Cập nhật      | Cung cấp tool definitions và instructions tập trung vào evidence |
| `workflows/review_workflow.py`   | Cập nhật      | Kết nối ContextBuilder, AgentLoop và kết quả cuối cùng           |
| `validators/review_validator.py` | Cập nhật      | Validate vị trí finding và khả năng truy vết evidence            |
| `tests/test_diff_parser.py`      | Thêm          | Kiểm thử diff/hunk parsing và line mapping                       |
| `tests/test_context_builder.py`  | Thêm/Cập nhật | Kiểm thử selection, budget và truncation                         |
| `tests/test_repository_tools.py` | Thêm          | Kiểm thử tool results, limits và path safety                     |
| `tests/test_agent_loop.py`       | Thêm/Cập nhật | Kiểm thử tool-call rounds, final response và loop limits         |
| `tests/test_review_agent.py`     | Cập nhật      | Kiểm thử tool availability và evidence-based output              |

## 7. Thứ tự triển khai (Implementation Order)

1. Kiểm tra các interface hiện có của engine và xác nhận contracts của tools.
2. Triển khai diff parser và unit tests.
3. Triển khai các repository access helpers an toàn dùng chung cho các tools.
4. Triển khai ba tools và đăng ký schemas của chúng.
5. Bổ sung context selection và token budget vào ContextBuilder.
6. Mở rộng AgentLoop để thực thi tool calls qua nhiều vòng.
7. Cập nhật ReviewAgent prompt và state handling.
8. Tăng cường evidence validation.
9. Tích hợp thông qua Review Workflow và chạy end-to-end tests.

## 8. Chiến lược kiểm thử (Testing Strategy)

- Unit tests cho diff files, hunk ranges, mapping dòng thêm/xóa và diff không hợp lệ.
- Tool tests cho các trường hợp đọc/tìm kiếm hợp lệ, file không tồn tại, kết quả quá lớn, traversal attempts và secret files bị chặn.
- Context tests chứng minh các mục liên quan được ưu tiên và budget được tuân thủ.
- AgentLoop tests cho một tool call, nhiều vòng, nhiều calls, provider errors, malformed arguments và dừng khi đạt max iterations.
- Integration test sử dụng fixture repository và PR diff đã biết.
- Regression test so sánh findings có và không có related context trên một tập dữ liệu nhỏ đã được chọn lọc.

## 9. Tiêu chí nghiệm thu (Acceptance Criteria)

- [ ] Diff được phân tích theo file/hunk với mapping chính xác đến dòng mới.
- [ ] Cả ba MVP tools hoạt động trên fixture repository.
- [ ] Quyền truy cập tool bị giới hạn trong repository root và đầu ra có giới hạn.
- [ ] ContextBuilder bổ sung source/test context liên quan mà không vượt quá budget được cấu hình.
- [ ] Agent có thể yêu cầu tool, nhận kết quả và tiếp tục reasoning qua nhiều vòng.
- [ ] Final findings có evidence với khả năng truy vết đến source path và line/snippet.
- [ ] Evidence không hợp lệ, không được hỗ trợ hoặc chưa hoàn chỉnh không được chuyển thành finding có độ tin cậy cao.
- [ ] Tool calls, iteration count, context selection và truncation được ghi log để debugging.
- [ ] Các Phase A tests hiện có và review output contract vẫn tương thích.

## 10. Rủi ro và quyết định (Risks and Decisions)

| Rủi ro                                                | Biện pháp giảm thiểu                                                                      |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Tool đọc secrets hoặc truy cập ra ngoài repository    | Path resolution giới hạn trong root, denylist/policy và tests                             |
| Tool outputs lớn tiêu tốn context                     | Giới hạn dòng/byte/token và metadata về truncation                                        |
| Agent lặp vô hạn hoặc gọi lại cùng tool               | Iteration/call limits, phát hiện repeated calls và timeout                                |
| Text search trả về symbol match sai                   | Gắn nhãn match kind; AST/LSP được để lại cho giai đoạn sau                                |
| Context selector bỏ sót dependency quan trọng         | Giữ diff là context bắt buộc; cho phép bounded on-demand tools                            |
| Evidence có tồn tại nhưng không chứng minh được claim | Validator kiểm tra khả năng truy vết; verifier/evaluation trong tương lai đo độ chính xác |

## 11. Sản phẩm bàn giao (Deliverable)

Một review run có thể bắt đầu từ PR diff, chủ động kiểm tra source code và tests thông qua ba tools, tiếp tục reasoning của LLM qua nhiều vòng tool, và trả về findings đã được validate với evidence có thể truy vết đến nội dung repository.

**Phase B chỉ được xem là hoàn thành khi các acceptance criteria đều đạt — không phải chỉ khi tools đã được đăng ký.**
