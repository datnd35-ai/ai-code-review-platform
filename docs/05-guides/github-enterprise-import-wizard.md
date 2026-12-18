# GitHub Enterprise Import Setup – Tab Guide

Tài liệu này mô tả chi tiết màn hình **GitHub Enterprise import setup** trong UI hiện tại, gồm:

- Mục đích của từng tab (step)
- Danh sách field ở mỗi tab
- Mục đích của từng field
- Quy tắc validate hiện có
- Gợi ý mapping theo hướng OneDev

> Phạm vi hiện tại bám theo prototype ở `frontend/angular-app/src/app/features/connections/pages/github-import-page/`.
> Backend wiring vẫn ở phase tiếp theo.

---

## 1) Mục tiêu màn hình

Màn hình này giúp người dùng cấu hình import repository từ GitHub/GitHub Enterprise theo luồng wizard 3 bước:

1. **Authenticate**: xác thực API URL + Personal Access Token.
2. **Repositories**: chọn phạm vi repository cần import.
3. **Import Rules**: định nghĩa rule import issue/mapping field.

Kết quả mong muốn:

- Kết nối GitHub hợp lệ
- Xác định tập repository cần import
- Có bộ rule import nhất quán trước khi lưu cấu hình

---

## 2) Cấu trúc tab/step

| Step | Nhãn trên UI            | Mục đích chính                          | Điều kiện mở step          |
| ---- | ----------------------- | --------------------------------------- | -------------------------- |
| 1    | `Step 1 / Authenticate` | Xác thực quyền truy cập GitHub API      | Luôn mở                    |
| 2    | `Step 2 / Repositories` | Chọn org/repository cần import          | Chỉ mở sau khi Step 1 pass |
| 3    | `Step 3 / Import Rules` | Cấu hình options import issue + mapping | Chỉ mở sau khi Step 2 pass |

---

## 3) Step 1 – Authenticate

### Mục đích

Đảm bảo hệ thống có thể gọi API GitHub (hoặc GitHub Enterprise Server) bằng token hợp lệ trước khi tải dữ liệu org/repo.

### Fields

| Field                          | Bắt buộc | Kiểu       | Ví dụ                                                          | Mục đích                                     |
| ------------------------------ | -------- | ---------- | -------------------------------------------------------------- | -------------------------------------------- |
| `GitHub API URL`               | Có       | Text (URL) | `https://api.github.com` hoặc `https://ghe.company.com/api/v3` | Xác định base endpoint để gọi API GitHub/GHE |
| `GitHub Personal Access Token` | Có       | Password   | `ghp_xxxxx...`                                                 | Cấp quyền authenticate và đọc org/repo       |

### Validate & hành vi hiện tại

- `GitHub API URL`
  - Không được rỗng
  - Phải là URL hợp lệ với protocol `http` hoặc `https`
- `GitHub Personal Access Token`
  - Không được rỗng
  - Độ dài tối thiểu 20 ký tự
- Khi bấm **Next**:
  - Gọi endpoint `/user` để verify token
  - Parse header `x-oauth-scopes`, yêu cầu đủ scope: `repo`, `read:org`
  - Nếu pass → unlock Step 2

### Ý nghĩa nghiệp vụ

Tab này giảm rủi ro fail ở bước import do sai URL, token hết hạn, hoặc thiếu scope.

---

## 4) Step 2 – Repositories

### Mục đích

Xác định phạm vi repository sẽ import vào hệ thống (toàn bộ hoặc chọn cụ thể).

### Fields

| Field                           | Bắt buộc            | Kiểu   | Giá trị                                                                     | Mục đích                                                                     |
| ------------------------------- | ------------------- | ------ | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `GitHub Organization`           | Không               | Select | Danh sách org từ API `/user/orgs`                                           | Giới hạn nguồn import theo org; để trống thì lấy repo cá nhân + collaborator |
| `Parent project`                | Không (prototype)   | Select | Giá trị mẫu: `AI Code Review Platform`, `Backend Services`, `Frontend Apps` | Nhóm repository import theo project cha trong hệ thống                       |
| `Import all repositories`       | Không               | Toggle | `on/off`                                                                    | `on`: import toàn bộ repo trong scope; `off`: người dùng chọn repo cụ thể    |
| `GitHub repositories to import` | Có khi toggle = off | Select | Danh sách repo từ `/orgs/{org}/repos` hoặc `/user/repos`                    | Chọn repository cụ thể để import                                             |

### Validate & hành vi hiện tại

- Nếu lỗi tải dữ liệu org/repo → chặn qua Step 3
- Nếu `Import all repositories = off` mà chưa chọn repo → báo lỗi bắt buộc
- Đổi organization sẽ reload danh sách repository theo org mới

### Ý nghĩa nghiệp vụ

Tab này kiểm soát phạm vi dữ liệu import, tránh import dư hoặc thiếu repository.

### Giải thích chi tiết field `Parent project`

`Parent project` là **nhóm cha** trong workspace nội bộ dùng để chứa các repository vừa import.

Hiểu đơn giản:

- Repository từ GitHub là dữ liệu nguồn (external).
- `Parent project` là cách ta **đặt chúng vào đúng cụm quản trị** trong hệ thống (internal).

#### Field này dùng để làm gì?

1. **Phân vùng quản trị**
   - Chia repo theo domain/team (ví dụ Backend, Frontend, Platform).
2. **Kế thừa cấu hình mặc định** (định hướng backend)
   - Rule review, notification, quyền truy cập, template pipeline có thể kế thừa từ project cha.
3. **Dễ theo dõi báo cáo**
   - Dashboard/metrics có thể lọc theo `Parent project` thay vì lọc từng repo rời rạc.

#### Cách chọn `Parent project` trong thực tế

- Nếu import repo backend service → chọn `Backend Services`.
- Nếu import repo UI/web app → chọn `Frontend Apps`.
- Nếu repo là core platform hoặc dùng chung toàn hệ thống → chọn `AI Code Review Platform`.

#### Ví dụ mapping

- `org-a/payment-api` + `org-a/auth-service` → `Backend Services`
- `org-a/web-portal` + `org-a/admin-ui` → `Frontend Apps`
- `org-a/review-orchestrator` → `AI Code Review Platform`

#### Hành vi hiện tại trong prototype

- Field này **chưa bắt buộc**.
- Giá trị đang là danh sách mẫu tĩnh.
- Chưa có backend persist/kế thừa cấu hình thật.

#### Rule đề xuất khi wire backend

Để tránh dữ liệu lộn xộn, nên áp dụng rule tối thiểu:

1. Nếu user không chọn, gán mặc định vào `Default`/`Uncategorized`.
2. Cùng một đợt import nhiều repo nên dùng **một** `Parent project` nhất quán.
3. Cho phép chuyển repo sang project cha khác sau import, nhưng cần audit log.
4. Khi project cha bị xóa/đổi tên, phải có cơ chế remap an toàn cho repo con.

---

## 5) Step 3 – Import Rules

### Mục đích

Định nghĩa rule khi import issue/label để đồng bộ semantics giữa GitHub và hệ thống nội bộ.

### Fields

| Field                   | Bắt buộc             | Kiểu   | Mục đích                                                              |
| ----------------------- | -------------------- | ------ | --------------------------------------------------------------------- |
| `Public roles`          | Không (prototype)    | Text   | Khai báo quyền public mặc định cho dữ liệu import (chưa wire backend) |
| `Import issues`         | Không                | Toggle | Bật/tắt import issue cùng repository                                  |
| `Closed issue state`    | Có (UI đánh dấu `*`) | Select | Chọn trạng thái nội bộ map cho issue closed từ GitHub                 |
| `Assignees issue field` | Có (UI đánh dấu `*`) | Select | Chọn field nội bộ dùng chứa assignee từ GitHub                        |

### Mapping panel: GitHub Label → Project Issue Field

Panel này cho phép map label GitHub sang field issue nội bộ:

- Cột trái: label GitHub (readonly), ví dụ: `bug`, `documentation`, `enhancement`, `question`...
- Cột phải: field đích trong hệ thống (`Severity`, `Component`, `Type`, `Team`)

Mục tiêu là chuẩn hóa cách diễn giải label để automation/reporting đồng nhất.

> Lưu ý: button xóa mapping đang ở mức UI prototype, chưa có xử lý logic đầy đủ.

### Validate & hành vi hiện tại (đã cập nhật)

- Nếu bật `Import issues`:
  - Bắt buộc chọn `Closed issue state`
  - Bắt buộc chọn `Assignees issue field`
  - Bắt buộc map label `bug` sang một field OneDev (khuyến nghị `Type` hoặc `Severity`)
- Nếu tắt `Import issues`:
  - Bỏ qua validate state/assignee/mapping khi save
- Khi bấm `Save options`:
  - Hệ thống validate Step 3
  - Build payload import options (UI-only) để sẵn sàng cho backend wiring

---

## 6) Tham chiếu OneDev (định hướng)

Dựa theo naming hiện tại (`oneDevIssueFields`) và luồng import, có thể tham chiếu mô hình OneDev theo hướng sau:

1. **State mapping**
   - GitHub `open/closed` ↔ state nội bộ (`Done/Closed/Resolved`)
2. **Assignee mapping**
   - GitHub assignees ↔ custom field tương ứng trong issue tracking nội bộ
3. **Label taxonomy mapping**
   - Label kỹ thuật (`bug`, `enhancement`, `question`) ↔ field phân loại (`Type`)
   - Label ưu tiên/mức độ ↔ field `Severity`
   - Label domain/team ↔ `Component` hoặc `Team`

Đề xuất rule tối thiểu cho MVP:

- Mỗi label GitHub chỉ map về **1 field đích rõ ràng**
- Không để trống mapping cho các label critical (ví dụ `bug`)
- Áp dụng cùng taxonomy cho tất cả kết nối GitHub Enterprise để tránh lệch báo cáo

---

## 7) Trạng thái triển khai hiện tại

- ✅ UI wizard 3 bước đã có
- ✅ Validate chính cho Step 1/Step 2 đã có
- ✅ Gọi API GitHub để verify token + load org/repo đã có
- ✅ Step 3 đã có validate chính theo rule OneDev tối thiểu (`bug` mapping bắt buộc)
- ⚠️ Save options hiện mới build payload + hiển thị thông báo, chưa persist backend

---

## 8) Checklist sử dụng nhanh (cho QA/UAT)

1. Nhập `GitHub API URL` đúng môi trường (`api.github.com` hoặc GHE `/api/v3`).
2. Dùng PAT có đủ `repo` + `read:org`.
3. Verify qua Step 1 thành công, chuyển được Step 2.
4. Ở Step 2:
   - test cả nhánh `Import all repositories = on`
   - test nhánh chọn repo cụ thể (toggle off)
5. Ở Step 3, kiểm tra chọn đầy đủ state/assignee field và mapping label chính.
6. Confirm trường hợp bật `Import issues` nhưng không map `bug` sẽ bị chặn save.

---

## 9) File liên quan

- UI template: `frontend/angular-app/src/app/features/connections/pages/github-import-page/github-import-page.component.html`
- UI logic: `frontend/angular-app/src/app/features/connections/pages/github-import-page/github-import-page.component.ts`
- Entry từ Connections: `frontend/angular-app/src/app/features/connections/pages/connections-page/connections-page.component.ts`
