from collections.abc import Sequence

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.github_account import GitHubAccount
from app.models.github_import_option import GitHubImportOption
from app.models.repository import Repository
from app.models.user import User
from app.schemas.github import (
    GitHubConnectRequest,
    GitHubConnectResponse,
    GitHubImportOptionsRequest,
    GitHubImportOptionsResponse,
    GitHubIssueLabelMapping,
    GitHubRepositoryItem,
)


class GitHubIntegrationError(Exception):
    pass


class GitHubClient:
    def __init__(self, base_url: str, personal_access_token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {personal_access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def get_authenticated_user(self) -> dict:
        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=20.0,
        ) as client:
            response = await client.get("/user")
        if response.status_code >= 400:
            raise GitHubIntegrationError("GitHub token không hợp lệ hoặc không đủ quyền truy cập.")
        return response.json()

    async def list_repositories(self) -> list[dict]:
        repositories: list[dict] = []
        page = 1

        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        ) as client:
            while True:
                response = await client.get(
                    "/user/repos",
                    params={
                        "per_page": 100,
                        "page": page,
                        "sort": "updated",
                    },
                )
                if response.status_code >= 400:
                    raise GitHubIntegrationError("Không thể lấy danh sách repositories từ GitHub.")

                payload = response.json()
                if not isinstance(payload, list):
                    raise GitHubIntegrationError("GitHub repositories response format is invalid.")

                page_items = payload
                if not page_items:
                    break

                repositories.extend(page_items)
                if len(page_items) < 100:
                    break
                page += 1

        return repositories

    async def list_pull_requests(self, repository_full_name: str) -> list[dict]:
        pull_requests: list[dict] = []
        page = 1

        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        ) as client:
            while True:
                response = await client.get(
                    f"/repos/{repository_full_name}/pulls",
                    params={
                        "state": "all",
                        "per_page": 100,
                        "page": page,
                        "sort": "updated",
                        "direction": "desc",
                    },
                )
                if response.status_code >= 400:
                    raise GitHubIntegrationError(
                        f"Không thể lấy danh sách pull requests từ GitHub cho repository {repository_full_name}.",
                    )

                payload = response.json()
                if not isinstance(payload, list):
                    raise GitHubIntegrationError(
                        f"GitHub pull requests response format is invalid for repository {repository_full_name}.",
                    )

                page_items = payload
                if not page_items:
                    break

                pull_requests.extend(page_items)
                if len(page_items) < 100:
                    break
                page += 1

        return pull_requests

    async def list_pull_request_files(self, repository_full_name: str, pull_request_number: int) -> list[dict]:
        files: list[dict] = []
        page = 1

        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        ) as client:
            while True:
                response = await client.get(
                    f"/repos/{repository_full_name}/pulls/{pull_request_number}/files",
                    params={
                        "per_page": 100,
                        "page": page,
                    },
                )
                if response.status_code >= 400:
                    raise GitHubIntegrationError(
                        f"Không thể lấy file changes cho PR #{pull_request_number} của {repository_full_name}.",
                    )

                payload = response.json()
                if not isinstance(payload, list):
                    raise GitHubIntegrationError(
                        f"GitHub pull request files response format is invalid for repository {repository_full_name}.",
                    )

                page_items = payload
                if not page_items:
                    break

                files.extend(page_items)
                if len(page_items) < 100:
                    break
                page += 1

        return files

    async def list_pull_request_review_comments(self, repository_full_name: str, pull_request_number: int) -> list[dict]:
        comments: list[dict] = []
        page = 1

        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        ) as client:
            while True:
                response = await client.get(
                    f"/repos/{repository_full_name}/pulls/{pull_request_number}/comments",
                    params={
                        "per_page": 100,
                        "page": page,
                    },
                )
                if response.status_code >= 400:
                    raise GitHubIntegrationError(
                        f"Không thể lấy review comments cho PR #{pull_request_number} của {repository_full_name}.",
                    )

                payload = response.json()
                if not isinstance(payload, list):
                    raise GitHubIntegrationError(
                        f"GitHub pull request comments response format is invalid for repository {repository_full_name}.",
                    )

                page_items = payload
                if not page_items:
                    break

                comments.extend(page_items)
                if len(page_items) < 100:
                    break
                page += 1

        return comments


async def connect_github_account(
    db: Session,
    payload: GitHubConnectRequest,
) -> GitHubConnectResponse:
    github_api_url = payload.github_api_url or settings.github_api_url
    token = payload.personal_access_token.get_secret_value()

    client = GitHubClient(base_url=github_api_url, personal_access_token=token)
    github_user = await client.get_authenticated_user()
    github_repositories = await client.list_repositories()

    github_account_id = str(github_user["id"])
    github_username = github_user["login"]

    resolved_email = payload.user_email or github_user.get("email")
    if not resolved_email:
        resolved_email = f"{github_username}@users.noreply.local"

    resolved_display_name = payload.display_name or github_user.get("name") or github_username

    user = _get_or_create_user(db, email=resolved_email, display_name=resolved_display_name)
    github_account = _get_or_create_github_account(
        db=db,
        user_id=user.id,
        provider_account_id=github_account_id,
        username=github_username,
        access_token=token,
    )

    synced_repositories = _sync_repositories(
        db=db,
        owner_id=user.id,
        repositories_data=github_repositories,
    )

    db.commit()

    return GitHubConnectResponse(
        account_username=github_account.username,
        provider_account_id=github_account.provider_account_id,
        user_email=user.email,
        repositories_synced=len(synced_repositories),
        repositories=[
            GitHubRepositoryItem(
                external_id=item.external_id,
                full_name=item.full_name,
                default_branch=item.default_branch,
                is_private=bool(repo_data.get("private", False)),
                html_url=repo_data.get("html_url"),
            )
            for item, repo_data in synced_repositories
        ],
    )


async def save_github_import_options(
    db: Session,
    payload: GitHubImportOptionsRequest,
) -> GitHubImportOptionsResponse:
    github_api_url = payload.github_api_url or settings.github_api_url
    token = payload.personal_access_token.get_secret_value()

    _validate_issue_import_option(
        import_issues=payload.issueImportOption.importIssues,
        closed_issue_state=payload.issueImportOption.closedIssueState,
        assignees_issue_field=payload.issueImportOption.assigneesIssueField,
        issue_label_mappings=payload.issueImportOption.issueLabelMappings,
    )

    client = GitHubClient(base_url=github_api_url, personal_access_token=token)
    github_user = await client.get_authenticated_user()

    github_account_id = str(github_user["id"])
    github_username = github_user["login"]

    resolved_email = github_user.get("email") or f"{github_username}@users.noreply.local"
    resolved_display_name = github_user.get("name") or github_username

    user = _get_or_create_user(db, email=resolved_email, display_name=resolved_display_name)
    github_account = _get_or_create_github_account(
        db=db,
        user_id=user.id,
        provider_account_id=github_account_id,
        username=github_username,
        access_token=token,
    )

    saved_option = _upsert_github_import_option(
        db=db,
        github_account_id=github_account.id,
        payload=payload,
        github_api_url=github_api_url,
    )
    db.commit()

    return GitHubImportOptionsResponse(
        account_username=github_account.username,
        provider_account_id=github_account.provider_account_id,
        integration_name=saved_option.integration_name,
        organization=saved_option.organization,
        parent_project=saved_option.parent_project,
        import_all_repositories=saved_option.import_all_repositories,
        repositories_count=len(saved_option.repositories),
        import_issues=saved_option.import_issues,
        issue_label_mappings_count=len(saved_option.issue_label_mappings),
    )


def _get_or_create_user(db: Session, email: str, display_name: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        user.display_name = display_name
        return user

    user = User(email=email, display_name=display_name)
    db.add(user)
    db.flush()
    return user


def _get_or_create_github_account(
    db: Session,
    user_id,
    provider_account_id: str,
    username: str,
    access_token: str,
) -> GitHubAccount:
    github_account = db.scalar(
        select(GitHubAccount).where(
            GitHubAccount.provider == "github",
            GitHubAccount.provider_account_id == provider_account_id,
        )
    )
    if github_account:
        github_account.user_id = user_id
        github_account.username = username
        github_account.access_token_encrypted = access_token
        return github_account

    github_account = GitHubAccount(
        user_id=user_id,
        provider="github",
        provider_account_id=provider_account_id,
        username=username,
        access_token_encrypted=access_token,
    )
    db.add(github_account)
    db.flush()
    return github_account


def _sync_repositories(
    db: Session,
    owner_id,
    repositories_data: Sequence[dict],
) -> list[tuple[Repository, dict]]:
    external_ids = {str(repo["id"]) for repo in repositories_data}

    existing_repositories = db.scalars(
        select(Repository).where(
            Repository.owner_id == owner_id,
            Repository.provider == "github",
        )
    ).all()

    existing_by_external_id = {
        repository.external_id: repository for repository in existing_repositories
    }

    synced: list[tuple[Repository, dict]] = []
    for repo_data in repositories_data:
        external_id = str(repo_data["id"])
        default_branch = repo_data.get("default_branch") or "main"

        repository = existing_by_external_id.get(external_id)
        if repository is None:
            repository = Repository(
                owner_id=owner_id,
                provider="github",
                external_id=external_id,
                full_name=repo_data["full_name"],
                description=repo_data.get("description"),
                owner_username=repo_data.get("owner", {}).get("login"),
                owner_avatar_url=repo_data.get("owner", {}).get("avatar_url"),
                html_url=repo_data.get("html_url"),
                is_private=bool(repo_data.get("private", False)),
                default_branch=default_branch,
                is_active=True,
            )
            db.add(repository)
            db.flush()
        else:
            repository.full_name = repo_data["full_name"]
            repository.description = repo_data.get("description")
            repository.owner_username = repo_data.get("owner", {}).get("login")
            repository.owner_avatar_url = repo_data.get("owner", {}).get("avatar_url")
            repository.html_url = repo_data.get("html_url")
            repository.is_private = bool(repo_data.get("private", False))
            repository.default_branch = default_branch
            repository.is_active = True

        synced.append((repository, repo_data))

    for repository in existing_repositories:
        if repository.external_id not in external_ids:
            repository.is_active = False

    return synced


def _validate_issue_import_option(
    *,
    import_issues: bool,
    closed_issue_state: str | None,
    assignees_issue_field: str | None,
    issue_label_mappings: list[GitHubIssueLabelMapping],
) -> None:
    if not import_issues:
        return

    if not closed_issue_state or not closed_issue_state.strip():
        raise GitHubIntegrationError("Missing closedIssueState for issue import option.")

    if not assignees_issue_field or not assignees_issue_field.strip():
        raise GitHubIntegrationError("Missing assigneesIssueField for issue import option.")

    if not issue_label_mappings:
        raise GitHubIntegrationError("At least one issueLabelMapping is required when importIssues=true.")

    for mapping in issue_label_mappings:
        if not mapping.gitHubIssueLabel.strip() or not mapping.oneDevIssueField.strip():
            raise GitHubIntegrationError("Issue label mapping entries must include both GitHub label and OneDev issue field.")


def _upsert_github_import_option(
    db: Session,
    *,
    github_account_id,
    payload: GitHubImportOptionsRequest,
    github_api_url: str,
) -> GitHubImportOption:
    option = db.scalar(
        select(GitHubImportOption).where(
            GitHubImportOption.github_account_id == github_account_id,
            GitHubImportOption.integration_name == payload.integrationName,
        )
    )

    mapping_json = [mapping.model_dump() for mapping in payload.issueImportOption.issueLabelMappings]
    normalized_repositories = [repo.strip() for repo in payload.repositories if repo.strip()]
    normalized_public_roles = [role.strip() for role in payload.issueImportOption.publicRoles if role.strip()]

    if option is None:
        option = GitHubImportOption(
            github_account_id=github_account_id,
            provider=payload.provider,
            integration_name=payload.integrationName,
            github_api_url=github_api_url,
            organization=payload.organization,
            parent_project=payload.parentProject,
            import_all_repositories=payload.importAllRepositories,
            repositories=normalized_repositories,
            public_roles=normalized_public_roles,
            import_issues=payload.issueImportOption.importIssues,
            closed_issue_state=payload.issueImportOption.closedIssueState,
            assignees_issue_field=payload.issueImportOption.assigneesIssueField,
            issue_label_mappings=mapping_json,
        )
        db.add(option)
        db.flush()
        return option

    option.provider = payload.provider
    option.github_api_url = github_api_url
    option.organization = payload.organization
    option.parent_project = payload.parentProject
    option.import_all_repositories = payload.importAllRepositories
    option.repositories = normalized_repositories
    option.public_roles = normalized_public_roles
    option.import_issues = payload.issueImportOption.importIssues
    option.closed_issue_state = payload.issueImportOption.closedIssueState
    option.assignees_issue_field = payload.issueImportOption.assigneesIssueField
    option.issue_label_mappings = mapping_json

    return option
