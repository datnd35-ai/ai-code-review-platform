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


def test_github_import_options_endpoint_success() -> None:
    client = TestClient(app)

    mock_response = {
        "account_username": "octocat",
        "provider_account_id": "1",
        "integration_name": "GitHub Enterprise",
        "organization": "acme",
        "parent_project": "Backend Services",
        "import_all_repositories": False,
        "repositories_count": 1,
        "import_issues": True,
        "issue_label_mappings_count": 2,
    }

    with patch(
        "app.api.v1.endpoints.github.save_github_import_options",
        new=AsyncMock(return_value=mock_response),
    ):
        response = client.post(
            "/api/v1/github/import-options",
            json={
                "personal_access_token": "ghp_mock_token_1234567890",
                "provider": "github-enterprise",
                "integrationName": "GitHub Enterprise",
                "github_api_url": "https://api.github.com",
                "organization": "acme",
                "parentProject": "Backend Services",
                "importAllRepositories": False,
                "repositories": ["acme/api"],
                "issueImportOption": {
                    "publicRoles": ["dev"],
                    "importIssues": True,
                    "closedIssueState": "Closed",
                    "assigneesIssueField": "Assignees",
                    "issueLabelMappings": [
                        {"gitHubIssueLabel": "bug", "oneDevIssueField": "Type::Bug"},
                        {"gitHubIssueLabel": "enhancement", "oneDevIssueField": "Type::Enhancement"},
                    ],
                },
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["integration_name"] == "GitHub Enterprise"
    assert payload["issue_label_mappings_count"] == 2
