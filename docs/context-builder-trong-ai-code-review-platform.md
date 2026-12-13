# **Context Builder là gì trong AI Code Review Platform?**

**Context Builder là thành phần chịu trách nhiệm thu thập, chọn lọc, tổ chức và chuẩn bị dữ liệu cần thiết trước khi gửi cho LLM phân tích code.**

Bạn có thể hiểu đơn giản:

> LLM giống như một kỹ sư được giao nhiệm vụ review code. Context Builder giống như người chuẩn bị hồ sơ, tài liệu và thông tin liên quan để kỹ sư đó hiểu đúng vấn đề trước khi bắt đầu review.

LLM không nên chỉ nhận một đoạn code riêng lẻ, vì đôi khi lỗi chỉ xuất hiện khi xem xét mối quan hệ giữa nhiều file.

## **1. Tại sao cần Context Builder?**

Giả sử developer tạo Pull Request với thay đổi:

`src/services/user.service.ts`

```ts
async getUser(id: string) {
  const user = await this.userRepository.findOne({
    where: { id }
  });

  return user.name;
}
```

Nếu chỉ gửi đoạn code này cho LLM, AI có thể phát hiện một vấn đề: `user` có thể là `null`.

Nhưng để hiểu chính xác hơn, AI cần biết:

- `userRepository` được khai báo thế nào?
- Hàm `getUser()` được gọi ở đâu?
- API xử lý trường hợp không tìm thấy user thế nào?
- Project có quy định xử lý exception không?
- Có test case cho trường hợp user không tồn tại không?

Đây chính là lý do cần Context Builder.

## **Không có Context Builder**

**Code Diff**

**LLM**

Thiếu thông tin liên quan, dễ hiểu sai code

## **Có Context Builder**

**Code Diff + Related Files + Tests + Project Guidelines**

**Context Builder**

Chọn lọc và tổ chức dữ liệu

**LLM**

Có đủ thông tin để phân tích tốt hơn

## **2. Context Builder cần thu thập những dữ liệu gì?**

Trong AI Code Review Platform, mình đề xuất 6 nhóm dữ liệu.

### **2.1 Pull Request Metadata**

Thông tin tổng quan về Pull Request.

Ví dụ:

```json
{
  "pr_number": 123,
  "title": "Fix user authentication",
  "description": "Improve user authentication handling",
  "base_branch": "main",
  "head_branch": "feature/auth",
  "author": "developer",
  "changed_files": 3
}
```

Mục đích: Giúp AI biết developer đang thực hiện thay đổi gì và mục tiêu của PR là gì.

### **2.2 Code Diff**

Đây là dữ liệu quan trọng nhất.

Code Diff thể hiện những dòng code được thêm, sửa hoặc xóa giữa hai phiên bản.

Ví dụ:

```diff
 async getUser(id: string) {
   const user = await this.userRepository.findOne({
     where: { id }
   });

-  return user?.name;
+  return user.name;
 }
```

Context Builder cần lấy:

- File path.
- Changed lines.
- Added lines.
- Deleted lines.
- Diff hunk.
- Base/head commit.

Mục đích: Tập trung cho AI vào những thay đổi của PR thay vì review lại toàn bộ repository.

### **2.3 Related Source Files**

Đây là phần rất quan trọng.

Giả sử PR thay đổi `user.service.ts`, Context Builder có thể lấy thêm:

```text
src/
├── users/
│   ├── user.service.ts       <-- Changed file
│   ├── user.controller.ts    <-- Related file
│   ├── user.repository.ts    <-- Related file
│   ├── user.entity.ts        <-- Related file
│   └── user.service.spec.ts  <-- Test file
```

Tại sao cần lấy thêm các file này?

| File                   | Thông tin cung cấp        |
| ---------------------- | ------------------------- |
| `user.service.ts`      | Logic đang được thay đổi  |
| `user.controller.ts`   | Cách service được sử dụng |
| `user.repository.ts`   | Cách truy xuất database   |
| `user.entity.ts`       | Cấu trúc dữ liệu          |
| `user.service.spec.ts` | Các trường hợp kiểm thử   |

Context Builder không nhất thiết phải lấy tất cả file. Nó cần tìm những file liên quan trực tiếp đến thay đổi.

### **2.4 Project Guidelines**

Đây là các quy định riêng của repository.

Ví dụ:

```md
# Coding Guidelines

1. Use TypeScript strict mode.
2. Avoid using any.
3. All API errors must use HttpException.
4. Services must use dependency injection.
5. New features should include unit tests.
```

Nguồn dữ liệu có thể lấy từ:

- `README.md`
- `CONTRIBUTING.md`
- `AGENTS.md`
- `docs/architecture.md`
- Các coding guidelines riêng của project.

Nhờ đó, AI có thể review dựa trên quy định thực tế của project thay vì chỉ dựa trên kiến thức lập trình chung.

### **2.5 Dependency Context**

Đây là thông tin về quan hệ phụ thuộc giữa các thành phần code.

Ví dụ:

```text
UserController
     |
     v
UserService
     |
     v
UserRepository
     |
     v
Database
```

Khi `UserService` thay đổi, Context Builder có thể lấy thêm thông tin về những thành phần liên quan.

Thông tin này có thể được cung cấp từ Dependency Graph hoặc quá trình phân tích source code.

### **2.6 Test Context**

Các test liên quan đến phần code thay đổi.

Ví dụ:

```ts
describe('getUser', () => {
  it('should return user when found', async () => {
    // ...
  });

  it('should handle user not found', async () => {
    // ...
  });
});
```

AI có thể dựa trên những test case hiện có để phát hiện trường hợp chưa được xử lý.

## **3. Context Builder hoạt động như thế nào?**

Mình đề xuất chia thành 7 bước.

## **Context Builder Pipeline**

1. **Fetch PR Data**  
   Lấy metadata, commit, diff và danh sách file thay đổi từ GitHub API.
2. **Parse Diff**  
   Phân tích diff để biết dòng nào được thêm, sửa, xóa.
3. **Classify Files**  
   Phân loại file: source code, test, configuration, documentation...
4. **Find Related Files**  
   Tìm các file liên quan bằng import, symbol, references hoặc dependency graph.
5. **Retrieve Guidelines**  
   Lấy coding guidelines, architecture documents và project conventions.
6. **Rank & Filter Context**  
   Xếp hạng mức độ liên quan, loại bỏ dữ liệu dư thừa và kiểm soát token budget.
7. **Build Review Context**  
   Tổng hợp tất cả dữ liệu thành một cấu trúc chuẩn để gửi cho Agent.

## **4. Context Builder trả về dữ liệu gì?**

Đây là phần quan trọng khi thiết kế backend.

Thay vì gửi dữ liệu rời rạc, Context Builder nên trả về một object có cấu trúc rõ ràng.

Ví dụ:

```python
class ReviewContext:
    pull_request: dict
    changed_files: list
    code_diffs: list
    related_files: list
    test_files: list
    project_guidelines: list
    dependencies: list
    token_budget: int
```

Ví dụ dữ liệu thực tế:

```json
{
  "pull_request": {
    "number": 123,
    "title": "Fix user authentication"
  },
  "changed_files": [
    {
      "path": "src/users/user.service.ts",
      "status": "modified"
    }
  ],
  "related_files": [
    "src/users/user.controller.ts",
    "src/users/user.repository.ts",
    "src/users/user.entity.ts"
  ],
  "test_files": [
    "src/users/user.service.spec.ts"
  ],
  "project_guidelines": [
    "Use strict TypeScript",
    "Handle null values",
    "Use HttpException for API errors"
  ],
  "token_budget": 12000
}
```

Đây là dữ liệu mà Agent sẽ sử dụng để thực hiện AI Review.

## **5. Context Builder xử lý Token như thế nào?**

Một trong những vấn đề lớn khi làm việc với LLM là giới hạn context window và chi phí token.

Giả sử repository của bạn có:

- 500 source files.
- 100.000 dòng code.
- 50 module.

Không nên gửi toàn bộ codebase vào LLM cho mỗi lần review.

Thay vào đó, cần lựa chọn dữ liệu theo mức độ liên quan.

Ví dụ phân bổ ngân sách token minh họa:

| Dữ liệu                       | Token budget |
| ----------------------------- | ------------ |
| PR Metadata                   | 500          |
| Code Diff                     | 3.000        |
| Related Files                 | 4.000        |
| Test Context                  | 2.000        |
| Project Guidelines            | 1.000        |
| Instructions và phần dự phòng | 1.500        |
| **Tổng**                      | **12.000**   |

Đây chỉ là ví dụ phân bổ, không phải giới hạn cố định. Token budget thực tế cần phụ thuộc model, context window và chi phí.

### **Cách lựa chọn dữ liệu**

Mình đề xuất ưu tiên theo thứ tự:

1. Code Diff – bắt buộc.
2. Changed File Context – bắt buộc.
3. Direct Dependencies – ưu tiên cao.
4. Related Tests – ưu tiên cao.
5. Project Guidelines – ưu tiên cao.
6. Other Dependencies – tùy ngân sách.

Không đủ token thì giảm dữ liệu ít liên quan trước, không nên cắt tùy tiện phần code diff cần thiết.

## **6. Context Builder khác Memory và Dependency Graph như thế nào?**

Đây là ba thành phần rất dễ bị nhầm lẫn.

| Thành phần       | Nhiệm vụ                                           | Ví dụ                        |
| ---------------- | -------------------------------------------------- | ---------------------------- |
| Context Builder  | Chuẩn bị dữ liệu cho một lần review                | Lấy PR diff và related files |
| Memory           | Lưu kiến thức có thể sử dụng giữa nhiều lần review | Lưu coding conventions       |
| Dependency Graph | Mô tả mối quan hệ giữa các thành phần code         | Service A gọi Service B      |

Mối quan hệ giữa chúng:

```text
             Pull Request
                  |
                  v
           Context Builder
                  |
          +-------+-------+
          |       |       |
          v       v       v
        Diff   Memory  Dependency
        Data   Data      Graph
          |       |       |
          +-------+-------+
                  |
                  v
             Review Context
                  |
                  v
               AI Agent
                  |
                  v
             Review Report
```

Dependency Graph và Memory là các nguồn cung cấp dữ liệu cho Context Builder. Context Builder tổng hợp những dữ liệu phù hợp rồi mới chuyển cho Agent.

Ngoài ra, trong quá trình suy luận, Agent có thể yêu cầu lấy thêm context bằng cách gọi tools. Vì vậy, Context Builder không nhất thiết chỉ chạy một lần.

## **7. Thiết kế source code cho Context Builder**

Với Python + FastAPI, mình đề xuất cấu trúc:

```text
ai-agent-engine/
│
├── context/
│   ├── builder.py
│   ├── context_schema.py
│   ├── context_ranker.py
│   ├── token_manager.py
│   │
│   ├── collectors/
│   │   ├── pr_collector.py
│   │   ├── diff_collector.py
│   │   ├── file_collector.py
│   │   ├── test_collector.py
│   │   └── guideline_collector.py
│   │
│   ├── analyzers/
│   │   ├── diff_parser.py
│   │   ├── file_classifier.py
│   │   └── dependency_analyzer.py
│   │
│   └── filters/
│       ├── relevance_filter.py
│       ├── secret_filter.py
│       └── generated_file_filter.py
│
└── ...
```

### **Trách nhiệm từng class**

| Class                | Trách nhiệm                 |
| -------------------- | --------------------------- |
| `ContextBuilder`     | Điều phối toàn bộ quá trình |
| `PRCollector`        | Lấy PR metadata             |
| `DiffCollector`      | Lấy code diff               |
| `DiffParser`         | Phân tích diff              |
| `FileClassifier`     | Phân loại file              |
| `FileCollector`      | Lấy source code liên quan   |
| `DependencyAnalyzer` | Tìm dependency              |
| `GuidelineCollector` | Lấy coding guidelines       |
| `ContextRanker`      | Xếp hạng dữ liệu            |
| `TokenManager`       | Quản lý token budget        |

Lưu ý: Đây là cấu trúc đề xuất để implement, chưa phải mô tả source code đã tồn tại trong dự án.

## **8. UI Context Builder nên có gì?**

Theo mình, không nhất thiết phải có một menu riêng cho Context Builder. Đây là một thành phần nội bộ của AI Engine.

Tuy nhiên, trong **Review Pipeline**, nên có một node tên `Build Context`.

- [Context Engineering: Level up your AI Code Reviews](https://images.openai.com/static-rsc-4/MHsvt5OlRgrsjWOSek_NCPZsWBmkgTV-5Sj9X-EoRyi-x8MhKsBqtRPOwbt_XffYKlAUMiTNESavlPYrUcnRf34p4NQgN6CAldi0lo6wlVECist7lh_9y6Z_TqxsgLaXZs4lpWYi3pC0J4c-fHVMedRGWiFRmnlENCyYNltjJN4?purpose=inline)
- [coderabbit.ai](https://www.coderabbit.ai/blog/context-engineering-ai-code-reviews?utm_source=chatgpt.com)

Khi click node này, Execution Panel có thể hiển thị:

| Tab             | Nội dung                     |
| --------------- | ---------------------------- |
| Overview        | Tổng quan context            |
| Changed Files   | Danh sách file thay đổi      |
| Related Files   | Các file liên quan           |
| Guidelines      | Coding guidelines            |
| Dependencies    | Các dependency được tìm thấy |
| Token Usage     | Token đã sử dụng             |
| Context Preview | Nội dung thực tế gửi cho LLM |

Đây là một tính năng rất hữu ích để AI Engineer debug tại sao AI lại đưa ra một finding sai.

## **9. Checklist triển khai Context Builder cho MVP**

**Context Builder Implementation**

# **0%**

- [ ] Fetch PR metadata từ GitHub
- [ ] Fetch và parse PR diff
- [ ] Phân loại changed files
- [ ] Lấy source code của changed files
- [ ] Lấy các file import trực tiếp
- [ ] Lấy test files liên quan
- [ ] Load project coding guidelines
- [ ] Filter generated files và sensitive data
- [ ] Tính token budget
- [ ] Build ReviewContext schema
- [ ] Hiển thị Context Preview trong Execution Panel

## **10. Kết luận: Hãy nhớ một điều**

Context Builder không phải là AI Model và cũng không phải Agent.

Nó là thành phần làm nhiệm vụ **Context Engineering**: đưa đúng thông tin, đúng thời điểm, đúng mức độ chi tiết đến LLM.

Trong AI Code Review Platform:

- GitHub Integration cung cấp dữ liệu.
- Context Builder lựa chọn và tổ chức dữ liệu.
- Agent Loop quyết định hành động.
- LLM thực hiện reasoning.
- Tools hỗ trợ kiểm tra.
- Result Validator xác minh kết quả.

**Ví dụ dễ nhớ:** Nếu AI Agent là một kỹ sư đang review code thì Context Builder chính là người chuẩn bị Pull Request, source code liên quan, tài liệu kiến trúc, coding guidelines và test cases để kỹ sư đó có đủ thông tin đưa ra nhận xét chính xác.
