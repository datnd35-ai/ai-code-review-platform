# GitHub Integration

Tài liệu triển khai kết nối GitHub Repository theo luồng giống OneDev (API URL + Personal Access Token).

## Luồng kết nối đã hỗ trợ

1. Người dùng nhập:
   - `GitHub API URL` (mặc định `https://api.github.com`)
   - `GitHub Personal Access Token` (khuyến nghị quyền `repo`, `read:org`)
2. Backend gọi GitHub API `/user` để xác thực token.
3. Backend gọi GitHub API `/user/repos` để lấy danh sách repositories.
4. Đồng bộ vào PostgreSQL:
   - `users`
   - `github_accounts`
   - `repositories`

## API endpoint

- `POST /api/v1/github/connect`

Request body:

```json
{
  "personal_access_token": "ghp_xxx",
  "github_api_url": "https://api.github.com",
  "user_email": "you@example.com",
  "display_name": "Your Name"
}
```

Response (rút gọn):

```json
{
  "account_username": "octocat",
  "provider_account_id": "123456",
  "user_email": "you@example.com",
  "repositories_synced": 5,
  "repositories": [
    {
      "external_id": "987654321",
      "full_name": "octocat/hello-world",
      "default_branch": "main",
      "is_private": false,
      "html_url": "https://github.com/octocat/hello-world"
    }
  ]
}
```

## Ghi chú bảo mật

- Bản MVP đang lưu token trong cột `github_accounts.access_token_encrypted` để phục vụ các bước tiếp theo.
- Ở production cần thay bằng cơ chế mã hóa secrets (KMS/Vault).
