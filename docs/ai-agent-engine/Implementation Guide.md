# AI Agent Engine – Architecture & Implementation Guide

Tài liệu giải thích cấu trúc source code `ai-agent-engine`, trách nhiệm của từng module và cách triển khai AI Engine cho **AI Code Review Platform**.

Cấu trúc được thiết kế theo hướng **Modular Architecture**, chia AI Engine thành các thành phần có trách nhiệm riêng biệt.

Để dễ hiểu, hãy tưởng tượng bạn đang xây dựng một hệ thống Code Review tự động:

1. Nhận yêu cầu review Pull Request.
2. Chuẩn bị source code và thông tin liên quan.
3. AI phân tích code.
4. AI sử dụng tools nếu cần.
5. Kiểm tra kết quả AI.
6. Trả về báo cáo Code Review.

Mỗi folder trong cấu trúc sẽ đảm nhiệm một phần công việc đó.

---

# 1. Tổng quan kiến trúc

## High-Level Architecture

```mermaid
flowchart TD
    A["AI Review Request<br/>Backend gửi yêu cầu review PR"]

    B["Harness<br/>Điều khiển vòng đời thực thi Agent"]

    B1["Agent Runner"]
    B2["Agent Loop"]
    B3["Agent State"]

    C["Context Builder<br/>Chuẩn bị dữ liệu đầu vào"]

    D["Review Agent<br/>Điều phối quá trình review"]

    D1["Logic Reviewer"]
    D2["Security Reviewer"]
    D3["Quality Reviewer"]

    E["Tools<br/>Đăng ký và thực thi công cụ"]

    F["Validator<br/>Kiểm tra kết quả"]

    G["Review Report<br/>Findings · Severity · File Path<br/>Line Number · Suggested Fix"]

    A --> B
    B --> B1
    B --> B2
    B --> B3

    B --> C
    C --> D

    D --> D1
    D --> D2
    D --> D3

    D <--> E
    D --> F
    F --> G
```

### Luồng xử lý tổng quát

| Component       | Responsibility                      |
| --------------- | ----------------------------------- |
| Harness         | Điều khiển vòng đời thực thi Agent  |
| Context Builder | Chuẩn bị dữ liệu đầu vào cho Agent  |
| Review Agent    | Điều phối quá trình review          |
| Reviewers       | Phân tích code theo từng chuyên môn |
| Tools           | Cung cấp công cụ cho Agent          |
| Validator       | Kiểm tra tính hợp lệ của kết quả    |
| Review Report   | Trả về kết quả Code Review          |

> **Lưu ý:** Đây là luồng khái niệm để dễ hình dung. Trong code thực tế, Agent Loop có thể gọi Tools nhiều lần, Context Builder có thể được sử dụng lại, và Workflow có thể điều phối các bước thay vì chỉ chạy tuần tự.

---

# 2. Giải thích từng folder

## 2.1. `harness/` – Bộ điều khiển Agent

**Harness chịu trách nhiệm quản lý quá trình thực thi Agent.**

Nó không trực tiếp phân tích code hay quyết định bug là gì. Nó quản lý việc Agent bắt đầu, chạy, sử dụng công cụ và kết thúc.

### Cấu trúc

```text
harness/
├── agent_runner.py
├── agent_loop.py
└── agent_state.py
```

| File              | Trách nhiệm                                  |
| ----------------- | -------------------------------------------- |
| `agent_runner.py` | Entry point để khởi chạy một Agent execution |
| `agent_loop.py`   | Quản lý vòng lặp LLM → Tool → LLM            |
| `agent_state.py`  | Lưu trạng thái trong quá trình Agent chạy    |

### A. `agent_runner.py`

Đây là nơi bắt đầu một phiên review.

Ví dụ:

```python
class AgentRunner:
    def __init__(self, agent, harness):
        self.agent = agent
        self.harness = harness

    async def run(self, review_request):
        state = self.harness.create_state(review_request)

        result = await self.harness.loop.run(
            agent=self.agent,
            state=state
        )

        return result
```

**Nhiệm vụ:**

- Nhận review request.
- Khởi tạo state.
- Gọi Agent Loop.
- Nhận kết quả cuối cùng.

### B. `agent_loop.py`

Đây là thành phần quan trọng nhất trong Harness.

Agent Loop cho phép Agent suy nghĩ và thực hiện nhiều bước thay vì chỉ gọi LLM một lần.

#### Agent Loop Flow

```mermaid
flowchart TD
    A["Start"] --> B["Send Context to LLM"]
    B --> C["LLM Returns Response"]
    C --> D{"Has Tool Calls?"}

    D -->|Yes| E["Execute Tools"]
    E --> F["Return Tool Results"]
    F --> B

    D -->|No| G["Finish"]
```

**Ví dụ thực tế:**

1. Lần 1: LLM phát hiện cần xem nội dung một file liên quan.
2. Lần 2: Agent gọi `read_file`.
3. Lần 3: LLM nhận nội dung file và tiếp tục phân tích.
4. Lần 4: Agent trả về findings.

### C. `agent_state.py`

Quản lý trạng thái hiện tại của Agent.

Ví dụ:

```python
class AgentState:
    def __init__(self, review_id):
        self.review_id = review_id
        self.messages = []
        self.tool_results = []
        self.findings = []
        self.iteration = 0
        self.status = "running"
```

**State có thể chứa:**

- Review ID.
- Conversation messages.
- Tool execution results.
- Findings.
- Số lần lặp.
- Trạng thái thực thi.

**MVP:** State có thể lưu trong memory. Chưa cần triển khai persistence phức tạp.

---

## 2.2. `agents/` – Định nghĩa Agent

Folder này chứa các Agent có nhiệm vụ cụ thể.

MVP hiện tại chỉ có một Agent:

```text
agents/
└── review_agent.py
```

Đây là **AI Review Agent**, chịu trách nhiệm phân tích Pull Request.

Ví dụ:

```python
class ReviewAgent:
    def __init__(self, llm, tools):
        self.llm = llm
        self.tools = tools

    async def execute(self, context):
        response = await self.llm.generate(
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert code reviewer."
                },
                {
                    "role": "user",
                    "content": context
                }
            ]
        )

        return response
```

**Trách nhiệm:**

- Nhận Review Context.
- Xác định cần phân tích những gì.
- Gọi LLM.
- Yêu cầu sử dụng tools nếu cần.
- Tạo kết quả review.

### Phân biệt Harness và Agent

| Component | Responsibility                        |
| --------- | ------------------------------------- |
| Harness   | Điều khiển Agent chạy như thế nào     |
| Agent     | Định nghĩa Agent cần làm công việc gì |

---

## 2.3. `reviewers/` – Các nhóm chuyên môn review code

Folder này chứa logic phân tích theo từng khía cạnh.

### Cấu trúc

```text
reviewers/
├── logic_reviewer.py
├── security_reviewer.py
└── quality_reviewer.py
```

| File                   | Phân tích                                         |
| ---------------------- | ------------------------------------------------- |
| `logic_reviewer.py`    | Bug, business logic, edge cases                   |
| `security_reviewer.py` | SQL Injection, XSS, authentication, authorization |
| `quality_reviewer.py`  | Code duplication, maintainability, readability    |

### Ví dụ: `security_reviewer.py`

```python
class SecurityReviewer:
    async def review(self, context):
        prompt = """
        Analyze the code for security vulnerabilities.

        Focus on:
        - SQL Injection
        - XSS
        - Authentication issues
        - Authorization issues
        - Sensitive data exposure
        """

        return await self.analyze(context, prompt)
```

> **Điểm quan trọng:** Trong MVP, các reviewer này có thể chỉ là các module chứa prompt và logic chuyên môn, không phải Agent độc lập.

### Review Agent sử dụng Reviewers

Ví dụ:

```python
logic_result = await logic_reviewer.review(context)

security_result = await security_reviewer.review(context)

quality_result = await quality_reviewer.review(context)
```

Sau đó tổng hợp kết quả.

---

## 2.4. `context/` – Chuẩn bị dữ liệu cho Agent

File:

```text
context/
└── context_builder.py
```

Đây là phần **Context Engineering**.

LLM không nên chỉ nhận mỗi đoạn diff của PR. Nó cần những thông tin liên quan để hiểu được code.

### Review Context Structure

Ví dụ, khi review một file:

```text
pull_request/
├── metadata
├── diff
├── changed_files
├── related_source_files
├── test_files
├── coding_guidelines
└── dependency_information
```

### Context Builder Workflow

Context Builder sẽ:

1. Thu thập PR metadata.
2. Parse code diff.
3. Lấy source file liên quan.
4. Lấy test liên quan.
5. Lấy coding guidelines.
6. Loại bỏ thông tin không cần thiết.
7. Tạo Review Context.

### Ví dụ implementation

```python
class ContextBuilder:
    async def build(self, pull_request):
        context = {
            "title": pull_request.title,
            "description": pull_request.description,
            "diff": pull_request.diff,
            "related_files": [],
            "test_files": [],
            "guidelines": []
        }

        return context
```

**Kết quả:** Một object `ReviewContext` có cấu trúc rõ ràng để Agent sử dụng.

---

## 2.5. `tools/` – Các công cụ Agent có thể sử dụng

Agent không thể tự truy cập mọi thứ trong hệ thống. Nó cần các tools được đăng ký và cấp quyền sử dụng.

### Cấu trúc

```text
tools/
├── registry.py
└── executor.py
```

| File          | Trách nhiệm                        |
| ------------- | ---------------------------------- |
| `registry.py` | Đăng ký và quản lý danh sách tools |
| `executor.py` | Thực thi tool được Agent yêu cầu   |

### Các tools cho AI Code Review

| Tool              | Chức năng                      |
| ----------------- | ------------------------------ |
| `read_file`       | Đọc nội dung file              |
| `search_code`     | Tìm kiếm source code           |
| `get_file_diff`   | Lấy diff của file              |
| `find_references` | Tìm nơi sử dụng function/class |
| `get_test_files`  | Tìm test liên quan             |

### A. Tool Registry

Giống như một danh mục các công cụ mà Agent được phép biết và sử dụng.

```python
class ToolRegistry:
    def __init__(self):
        self.tools = {}

    def register(self, name, tool):
        self.tools[name] = tool

    def get(self, name):
        return self.tools.get(name)

    def list_tools(self):
        return list(self.tools.keys())
```

### B. Tool Executor

Thực hiện công cụ theo yêu cầu của Agent.

```python
class ToolExecutor:
    def __init__(self, registry):
        self.registry = registry

    async def execute(self, tool_name, arguments):
        tool = self.registry.get(tool_name)

        if not tool:
            raise ValueError("Tool not found")

        return await tool.execute(**arguments)
```

### Tool Execution Flow

```mermaid
flowchart TD
    A["AI Agent"] -->|"Request: read_file(auth.service.ts)"| B["Tool Registry"]
    B -->|"Find read_file"| C["Tool Executor"]
    C -->|"Execute"| D["File Content"]
    D --> A
```

---

## 2.6. `validators/` – Kiểm tra kết quả AI

File:

```text
validators/
└── review_validator.py
```

Đây là một thành phần rất quan trọng vì LLM có thể tạo ra kết quả không chính xác.

### Ví dụ AI trả về

```json
{
  "severity": "HIGH",
  "file_path": "src/auth.service.ts",
  "line": 150,
  "message": "Potential SQL Injection"
}
```

### Validator cần kiểm tra

- JSON có đúng schema không?
- Severity có hợp lệ không?
- File có tồn tại trong PR không?
- Line number có hợp lệ không?
- Finding có thực sự liên quan đến diff không?
- Có duplicate findings không?

### Ví dụ implementation

```python
class ReviewValidator:
    def validate(self, finding, review_context):
        if finding.file_path not in review_context.changed_files:
            return False

        if finding.line not in review_context.valid_diff_lines:
            return False

        return True
```

> **Lưu ý:** Không nên chỉ kiểm tra file và line rồi kết luận finding đúng. Đây là kiểm tra tính hợp lệ về cấu trúc và vị trí; chất lượng phát hiện bug vẫn cần đánh giá riêng.

---

## 2.7. `workflows/` – Định nghĩa quy trình Review

File:

```text
workflows/
└── review_workflow.py
```

Workflow mô tả các bước nghiệp vụ cần thực hiện để hoàn thành một lần Code Review.

### Review Workflow

```mermaid
flowchart TD
    A["Start Review"] --> B["Build Context"]
    B --> C["Logic Review"]
    C --> D["Security Review"]
    D --> E["Quality Review"]
    E --> F["Merge Findings"]
    F --> G["Validate Findings"]
    G --> H["Generate Report"]
```

### Ví dụ implementation

```python
class ReviewWorkflow:
    def __init__(
        self,
        context_builder,
        logic_reviewer,
        security_reviewer,
        quality_reviewer,
        validator
    ):
        self.context_builder = context_builder
        self.logic_reviewer = logic_reviewer
        self.security_reviewer = security_reviewer
        self.quality_reviewer = quality_reviewer
        self.validator = validator

    async def run(self, pull_request):
        context = await self.context_builder.build(pull_request)

        logic = await self.logic_reviewer.review(context)
        security = await self.security_reviewer.review(context)
        quality = await self.quality_reviewer.review(context)

        findings = logic + security + quality

        return self.validator.validate_all(
            findings,
            context
        )
```

**MVP:** Workflow có thể chạy tuần tự như trên.

Khi phát triển lớn hơn, bạn có thể sử dụng graph workflow để hỗ trợ:

- Conditional execution.
- Branching.
- Parallel execution.
- Retry và error handling.

---

# 3. Phân biệt các thành phần dễ nhầm lẫn

Đây là bảng quan trọng cần nắm rõ khi thiết kế AI Engine.

| Thành phần      | Câu hỏi nó trả lời                            |
| --------------- | --------------------------------------------- |
| Harness         | Agent được thực thi và kiểm soát như thế nào? |
| Agent Loop      | Agent tiếp tục suy nghĩ và gọi tools ra sao?  |
| Agent           | Ai chịu trách nhiệm thực hiện nhiệm vụ?       |
| Reviewer        | Phân tích code theo chuyên môn nào?           |
| Context Builder | Agent cần những dữ liệu gì để làm việc?       |
| Tool Registry   | Agent được phép sử dụng tools nào?            |
| Tool Executor   | Làm thế nào để thực thi tool?                 |
| Validator       | Kết quả trả về có hợp lệ không?               |
| Workflow        | Các bước review được tổ chức ra sao?          |

### 4 điểm cần ghi nhớ

**1. Agent Loop không phải Workflow**

- Loop là vòng lặp tương tác LLM và tools.
- Workflow là quy trình gồm nhiều bước.

**2. Reviewer không nhất thiết là Agent**

Reviewer có thể chỉ là một module phân tích.

**3. Tool Registry không thực thi tool**

- Registry quản lý tools.
- Executor thực hiện chúng.

**4. Context Builder không phải Memory**

- Context Builder tạo context cho một task.
- Memory lưu trữ thông tin có thể tái sử dụng giữa các lần chạy.

---

# 4. Thứ tự implement thực tế cho MVP

Mình đề xuất triển khai theo thứ tự sau, thay vì code tất cả folder cùng lúc.

| Step | Component                | Implementation                                                 |
| ---- | ------------------------ | -------------------------------------------------------------- |
| 1    | Context Builder          | Xây dựng `ReviewContext` từ PR metadata, diff và changed files |
| 2    | Review Agent             | Gọi LLM và tạo kết quả review có cấu trúc JSON                 |
| 3    | Reviewers                | Tách prompt và logic cho Logic, Security, Quality              |
| 4    | Tool Registry + Executor | Thêm `read_file`, `search_code`, `get_file_diff`               |
| 5    | Agent State + Agent Loop | Hỗ trợ Agent gọi tool và tiếp tục phân tích                    |
| 6    | Agent Runner / Harness   | Kết nối các thành phần và quản lý execution                    |
| 7    | Review Validator         | Validate schema, file path, line number và findings            |
| 8    | Review Workflow          | Điều phối toàn bộ quy trình review                             |

### Implementation Roadmap

```mermaid
flowchart TD
    A["1. Context Builder"] --> B["2. Review Agent"]
    B --> C["3. Reviewers"]
    C --> D["4. Tool Registry + Executor"]
    D --> E["5. Agent State + Agent Loop"]
    E --> F["6. Agent Runner / Harness"]
    F --> G["7. Review Validator"]
    G --> H["8. Review Workflow"]
```

> Thứ tự trên là thứ tự triển khai để dễ kiểm thử; không có nghĩa các thành phần phải phụ thuộc tuần tự tuyệt đối vào nhau.

---

# 5. Kết quả kiến trúc MVP

## AI Agent Engine – MVP Architecture

```mermaid
flowchart TD
    A["AI Agent Engine"]

    A --> B["Harness"]
    A --> C["Agents"]
    A --> D["Reviewers"]
    A --> E["Context"]
    A --> F["Tools"]
    A --> G["Validators"]
    A --> H["Workflows"]

    B --> B1["Agent Runner"]
    B --> B2["Agent Loop"]
    B --> B3["Agent State"]

    C --> C1["1 AI Review Agent"]

    D --> D1["Logic"]
    D --> D2["Security"]
    D --> D3["Quality"]

    E --> E1["Context Builder"]

    F --> F1["Registry"]
    F --> F2["Executor"]

    G --> G1["Review Validator"]

    H --> H1["Review Workflow"]
```

### MVP Folder Structure

```text
ai-agent-engine/
├── harness/
│   ├── agent_runner.py
│   ├── agent_loop.py
│   └── agent_state.py
│
├── agents/
│   └── review_agent.py
│
├── reviewers/
│   ├── logic_reviewer.py
│   ├── security_reviewer.py
│   └── quality_reviewer.py
│
├── context/
│   └── context_builder.py
│
├── tools/
│   ├── registry.py
│   └── executor.py
│
├── validators/
│   └── review_validator.py
│
└── workflows/
    └── review_workflow.py
```

---

# 6. Kết luận – Quan điểm kiến trúc

Đối với MVP, bạn không cần xây dựng một Agent Framework quá phức tạp.

Hãy ưu tiên:

1. Một AI Review Agent chạy ổn định.
2. Có khả năng sử dụng tools.
3. Kiểm soát được execution.
4. Có Context Builder cung cấp dữ liệu phù hợp.
5. Có Validator kiểm tra kết quả.
6. Trả về findings đáng tin cậy.

**Đây mới là phần cốt lõi tạo ra giá trị của AI Code Review Platform.**
