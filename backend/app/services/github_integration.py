from collections.abc import Sequence

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.schemas.github import GitHubConnectRequest, GitHubConnectResponse, GitHubRepositoryItem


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

                page_items = response.json()
                if not page_items:
                    break

                repositories.extend(page_items)
                if len(page_items) < 100:
                    break
                page += 1

        return repositories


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
                default_branch=default_branch,
                is_active=True,
            )
            db.add(repository)
            db.flush()
        else:
            repository.full_name = repo_data["full_name"]
            repository.default_branch = default_branch
            repository.is_active = True

        synced.append((repository, repo_data))

    for repository in existing_repositories:
        if repository.external_id not in external_ids:
            repository.is_active = False

    return synced
