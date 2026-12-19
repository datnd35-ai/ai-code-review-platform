# Kế hoạch dài hạn — Đổi mới tạo lợi thế cạnh tranh

## Mục tiêu tài liệu

Tài liệu này tổng hợp các hướng đổi mới chiến lược để phát triển dài hạn cho dự án **AI Code Review Platform**, với trọng tâm là lợi thế cạnh tranh bền vững theo thời gian.

## Định hướng sản phẩm

### AI Engineering Quality Platform

Từ một AI reviewer thành hệ thống kiểm soát chất lượng phần mềm chủ động, có khả năng học từ team và đo lường rủi ro.

## Lộ trình dài hạn (gợi ý)

- **Giai đoạn 1 (0–6 tháng):** Hoàn thiện Rule Learning, Evidence-Based Review và Risk-Based Review cho một repository.
- **Giai đoạn 2 (6–12 tháng):** Mở rộng multi-stage review trong SDLC và governance cho AI-generated code.
- **Giai đoạn 3 (12+ tháng):** Triển khai Architecture Graph + cross-repository impact analysis ở quy mô tổ chức.

---

## Innovation 1 — Review Agent có khả năng học quy tắc riêng của từng team

Đây là hướng mình đánh giá rất cao.

Thông thường một team có những quy tắc mà không phải lúc nào cũng nằm trong tài liệu:

- Không được gọi API trực tiếp từ Angular Component.
- Không được subscribe Observable mà thiếu cơ chế cleanup.
- Không được tạo thêm một Service nếu đã có abstraction tương ứng.
- Mọi API call phải xử lý timeout và error state.
- Phải tuân thủ coding convention và kiến trúc module.
- Những business rule đặc thù chỉ team mới biết.

Bạn có thể xây một hệ thống **Engineering Knowledge & Rule Learning**.

### Luồng hoạt động

1. AI Review tìm ra một vấn đề và đưa comment.
2. Developer Accept, Reject hoặc Mark as Not Applicable.
3. Hệ thống lưu feedback kèm code context, rule và lý do.
4. Agent phân tích feedback theo thời gian.
5. Tạo candidate rule hoặc cập nhật confidence của rule.
6. Tech Lead duyệt rule.
7. Rule được áp dụng cho các PR tiếp theo.

### Ví dụ

Team thường xuyên Reject các finding liên quan đến việc ép kiểu `as any` trong một số trường hợp hợp lệ.

Agent nhận ra pattern này và đề xuất:

- Rule: Avoid flagging safe type assertions in generated API models.
- Scope: `src/generated/**`
- Confidence: High.
- Evidence: 27 rejected findings.
- Action: Disable this rule in generated files.

**Điểm quan trọng:** Không cho Agent tự ý sửa global rules mà không có governance.

Cần có:

- Rule Versioning.
- Rule Approval.
- Rule Confidence.
- Rule Scope.
- Rule Analytics.
- Rollback.

Đây là một hướng để tạo lợi thế tích lũy: càng dùng lâu, sản phẩm càng hiểu engineering standards của khách hàng.

Các nền tảng hiện tại cũng đang phát triển custom rules và learning từ feedback, nên innovation của bạn cần tiến thêm tới quản lý vòng đời rule, đo hiệu quả và khả năng giải thích, thay vì chỉ thêm một file prompt.

---

## Innovation 2 — AI Code Review trước khi code được tạo ra

Hiện tại phần lớn workflow là:

- Developer / Coding Agent viết code.
- Pull Request được tạo.
- AI Review phát hiện lỗi.

Bạn có thể phát triển thành hệ thống review nhiều giai đoạn.

### Stage 1 — Requirement Review

Kiểm tra requirement, acceptance criteria, thiết kế và các rủi ro trước khi coding.

### Stage 2 — Implementation Review

Kiểm tra code khi Coding Agent đang implement, phát hiện deviation khỏi requirement và engineering rules.

### Stage 3 — PR Review

Review Diff, test, security, architecture và regression risk.

### Stage 4 — Production Risk Review

Đánh giá rủi ro của thay đổi trước khi merge hoặc deploy.

Điều này biến sản phẩm thành một quality gate trong SDLC thay vì một tool chỉ comment trên PR.

---

## Innovation 3 — Architecture-aware Review Agent

Đây có thể là tính năng cao cấp nhất của sản phẩm.

Hiện tại, một PR có thể nhìn hoàn toàn hợp lý trong repository của nó nhưng lại phá vỡ hệ thống bên ngoài.

Ví dụ:

- Backend thay đổi API response.
- Frontend vẫn sử dụng contract cũ.
- Shared Library thay đổi method signature.
- Các service khác vẫn phụ thuộc interface cũ.
- Database schema thay đổi nhưng chưa có migration tương thích.

Bạn có thể phát triển:

**Architecture Graph + Dependency Impact Analysis**

### Ví dụ hệ thống graph

```text
Frontend
   |
   v
API Gateway
   |
   v
User Service
   |
   v
PostgreSQL

User Service
   |
   v
Notification Service
```

Khi User Service thay đổi API, Agent sẽ:

1. Tìm các consumer của API.
2. Xác định interface hoặc contract bị thay đổi.
3. Tìm các repository liên quan.
4. Kiểm tra compatibility.
5. Phát hiện consumer chưa được cập nhật.
6. Tạo Impact Report.

Đây là một dạng review có chiều sâu mà diff-only review không giải quyết tốt. Các sản phẩm như Qodo đã đi theo hướng cross-repository context, nên nếu chọn hướng này bạn cần tập trung vào chất lượng dependency graph, contract analysis và độ chính xác của impact report.

---

## Innovation 4 — AI Review có khả năng chứng minh finding

Mình nghĩ đây là tính năng rất quan trọng để tạo trust.

Hiện tại AI thường trả về:

> Potential null pointer exception.

Nhưng developer sẽ hỏi:

- Có thật sự xảy ra không?
- Điều kiện nào dẫn tới bug?
- Code path nào gây lỗi?
- Đây là bug hay chỉ là assumption?
- Có test chứng minh được không?

Bạn có thể xây **Evidence-Based Review**.

### Một finding cần có

| Thuộc tính        | Ý nghĩa                        |
| ----------------- | ------------------------------ |
| Finding           | Vấn đề được phát hiện          |
| Evidence          | Code hoặc data flow chứng minh |
| Trigger Condition | Điều kiện gây lỗi              |
| Impact            | Ảnh hưởng tới hệ thống         |
| Confidence        | Mức độ tin cậy                 |
| Reproduction      | Test hoặc cách tái hiện        |
| Suggested Fix     | Giải pháp đề xuất              |
| Validation        | Cách xác minh fix              |

### Ví dụ

**Finding:** Potential null dereference in `UserProfileComponent`.

**Evidence:**

- API trả về `user: null` khi user không tồn tại.
- Component đọc `user.name` trước khi kiểm tra.
- Không có null guard trong code path.

**Suggested Fix:**

- Add null guard.
- Add unit test for missing user.
- Verify loading and error state.

Nếu Agent không tìm được evidence đủ mạnh, nó nên trả về **Unverified Concern** thay vì báo một bug với mức confidence cao.

---

## Innovation 5 — Risk-Based Review thay vì review tất cả mọi thứ

Một team có hàng trăm PR mỗi tháng không muốn nhận hàng nghìn comment.

Sản phẩm nên biết khi nào cần review sâu.

| Thay đổi            | Review Strategy            |
| ------------------- | -------------------------- |
| Update CSS          | Quick review               |
| Refactor component  | Standard review            |
| Authentication      | Deep security review       |
| Payment logic       | Deep business logic review |
| Database migration  | Data integrity review      |
| API contract        | Compatibility review       |
| Core infrastructure | Architecture review        |

Agent phân tích PR rồi tự lựa chọn:

- Model phù hợp.
- Số lượng reviewer agents.
- Tool cần gọi.
- Mức độ đọc context.
- Chi phí review.
- Độ sâu evaluation.

Bạn sẽ có một hệ thống tối ưu giữa **Accuracy, Latency và Cost**.

Đây là điểm có thể giúp SaaS có economics tốt hơn nếu triển khai hiệu quả.

---

## Innovation 6 — Review AI-generated Code đặc biệt

Một hướng kinh doanh đáng chú ý là review code do AI coding agent tạo ra.

Ví dụ:

- Claude Code.
- Cursor.
- GitHub Copilot.
- Codex.
- Các Coding Agent nội bộ.

Thay vì chỉ review một PR thông thường, hệ thống có thể nhận:

- Task Requirement.
- Agent Plan.
- Code Changes.
- Tool Execution Logs.
- Test Results.
- PR Diff.

Sau đó xác minh:

1. Agent có làm đúng requirement không?
2. Có implement thừa hoặc thiếu không?
3. Có bỏ qua acceptance criteria không?
4. Có tự sửa test để che lỗi không?
5. Có tạo code không tuân thủ architecture không?
6. Có thay đổi ngoài scope không?

Sản phẩm trở thành một **Independent Verification Layer for AI Software Engineering**.

Đây là positioning mình thấy khá hấp dẫn trong bối cảnh coding agents ngày càng tạo ra nhiều code hơn. Tuy nhiên, thị trường đã có sản phẩm tích hợp coding agent và governance, nên bạn cần chọn một workflow mà các công cụ lớn chưa giải quyết tốt thay vì chỉ thêm một reviewer nữa.
