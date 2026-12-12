from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app


def test_github_connect_endpoint_success() -> None:
    client = TestClient(app)

    mock_response = {
        "account_username": "octocat",
        "provider_account_id": "1",
        "user_email": "octocat@example.com",
        "repositories_synced": 1,
        "repositories": [
            {
                "external_id": "100",
                "full_name": "octocat/hello-world",
                "default_branch": "main",
                "is_private": False,
                "html_url": "https://github.com/octocat/hello-world",
            }
        ],
    }

    with patch(
        "app.api.v1.endpoints.github.connect_github_account",
        new=AsyncMock(return_value=mock_response),
    ):
        response = client.post(
            "/api/v1/github/connect",
            json={
                "personal_access_token": "ghp_mock_token_1234567890",
                "github_api_url": "https://api.github.com",
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["account_username"] == "octocat"
    assert payload["repositories_synced"] == 1
