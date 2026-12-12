import uuid
from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.code_review import CodeReview
from app.models.github_account import GitHubAccount
from app.models.github_import_option import GitHubImportOption
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.user import User
from app.schemas.repository import (
    ConnectableRepositoryItemResponse,
    GithubAccountItemResponse,
    RepositoryBulkConnectRequest,
    RepositoryBulkConnectResponse,
    RepositoryItemResponse,
    RepositoryListResponse,
    RepositoryListStatsResponse,
    RepositoryStatusUpdateRequest,
    RepositoryStatusUpdateResponse,
)
from app.services.github_integration import GitHubClient, GitHubIntegrationError

router = APIRouter(prefix="/repositories", tags=["repositories"])

DEFAULT_AVATAR = "https://avatars.githubusercontent.com/u/9919?v=4"


@router.get("", response_model=RepositoryListResponse)
def list_repositories(db: Session = Depends(get_db)) -> RepositoryListResponse:
    repositories = db.scalars(select(Repository).order_by(Repository.created_at.desc())).all()

    repository_ids = [repository.id for repository in repositories]

    pull_request_counts: dict[str, int] = {}
    review_counts: dict[str, int] = {}
    last_review_dates: dict[str, str] = {}

    if repository_ids:
        pull_request_rows = db.execute(
            select(PullRequest.repository_id, func.count(PullRequest.id))
            .where(PullRequest.repository_id.in_(repository_ids))
            .group_by(PullRequest.repository_id)
        ).all()
        pull_request_counts = {str(repo_id): int(count) for repo_id, count in pull_request_rows}

        review_rows = db.execute(
            select(PullRequest.repository_id, func.count(CodeReview.id))
            .join(CodeReview, CodeReview.pull_request_id == PullRequest.id)
            .where(PullRequest.repository_id.in_(repository_ids))
            .group_by(PullRequest.repository_id)
        ).all()
        review_counts = {str(repo_id): int(count) for repo_id, count in review_rows}

        last_review_rows = db.execute(
            select(PullRequest.repository_id, func.max(CodeReview.created_at))
            .join(CodeReview, CodeReview.pull_request_id == PullRequest.id)
            .where(PullRequest.repository_id.in_(repository_ids))
            .group_by(PullRequest.repository_id)
        ).all()
        last_review_dates = {
            str(repo_id): reviewed_at.astimezone(timezone.utc).isoformat() if reviewed_at else None
            for repo_id, reviewed_at in last_review_rows
        }

    items: list[RepositoryItemResponse] = []
    for repository in repositories:
        repository_id = str(repository.id)
        full_name = repository.full_name
        owner = repository.owner_username or full_name.split("/")[0]
        name = full_name.split("/")[-1]
        visibility = "PRIVATE" if repository.is_private else "PUBLIC"
        status_label = "ACTIVE" if repository.is_active else "INACTIVE"

        items.append(
            RepositoryItemResponse(
                id=repository_id,
                name=name,
                full_name=full_name,
                description=repository.description or "No description",
                owner=owner,
                avatar_url=repository.owner_avatar_url or DEFAULT_AVATAR,
                visibility=visibility,
                default_branch=repository.default_branch,
                pull_request_count=pull_request_counts.get(repository_id, 0),
                review_count=review_counts.get(repository_id, 0),
                last_review_at=last_review_dates.get(repository_id),
                connected_at=repository.created_at.astimezone(timezone.utc).isoformat(),
                status=status_label,
            )
        )

    stats = RepositoryListStatsResponse(
        total_repositories=len(items),
        active_repositories=len([item for item in items if item.status == "ACTIVE"]),
        total_pull_requests=sum(item.pull_request_count for item in items),
        total_reviews=sum(item.review_count for item in items),
    )

    return RepositoryListResponse(stats=stats, items=items)


@router.get("/github-accounts", response_model=list[GithubAccountItemResponse])
def list_github_accounts(db: Session = Depends(get_db)) -> list[GithubAccountItemResponse]:
    rows = db.execute(
        select(GitHubAccount, User)
        .join(User, User.id == GitHubAccount.user_id)
        .where(GitHubAccount.provider == "github")
        .order_by(GitHubAccount.username.asc())
    ).all()

    return [
        GithubAccountItemResponse(
            id=str(account.id),
            username=account.username,
            display_name=user.display_name or account.username,
        )
        for account, user in rows
    ]


@router.get("/connectable", response_model=list[ConnectableRepositoryItemResponse])
async def list_connectable_repositories(
    account_id: str | None = None,
    db: Session = Depends(get_db),
) -> list[ConnectableRepositoryItemResponse]:
    account_uuid: uuid.UUID | None = None
    if account_id:
        try:
            account_uuid = uuid.UUID(account_id)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid account_id") from exc

    try:
        await _refresh_repositories_from_github(db=db, account_uuid=account_uuid)
    except GitHubIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    query = (
        select(Repository, GitHubAccount)
        .join(User, User.id == Repository.owner_id)
        .join(
            GitHubAccount,
            (GitHubAccount.user_id == User.id) & (GitHubAccount.provider == "github"),
        )
        .where(Repository.provider == "github", Repository.is_active.is_(False))
        .order_by(Repository.full_name.asc())
    )

    if account_uuid:
        query = query.where(GitHubAccount.id == account_uuid)

    rows = db.execute(query).all()

    items: list[ConnectableRepositoryItemResponse] = []
    for repository, account in rows:
        full_name = repository.full_name
        owner = repository.owner_username or full_name.split("/")[0]
        items.append(
            ConnectableRepositoryItemResponse(
                id=str(repository.id),
                name=full_name.split("/")[-1],
                full_name=full_name,
                description=repository.description or "No description",
                owner=owner,
                avatar_url=repository.owner_avatar_url or DEFAULT_AVATAR,
                visibility="PRIVATE" if repository.is_private else "PUBLIC",
                default_branch=repository.default_branch,
                account_id=str(account.id),
            )
        )

    return items


@router.post("/connect", response_model=RepositoryBulkConnectResponse)
def connect_repositories(
    payload: RepositoryBulkConnectRequest,
    db: Session = Depends(get_db),
) -> RepositoryBulkConnectResponse:
    if not payload.repository_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="repository_ids is required")

    repository_uuids: list[uuid.UUID] = []
    for repository_id in payload.repository_ids:
        try:
            repository_uuids.append(uuid.UUID(repository_id))
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid repository id") from exc

    repositories = db.scalars(select(Repository).where(Repository.id.in_(repository_uuids))).all()

    for repository in repositories:
        repository.is_active = True

    db.commit()
    return RepositoryBulkConnectResponse(connected_count=len(repositories))


async def _refresh_repositories_from_github(db: Session, account_uuid: uuid.UUID | None) -> None:
    accounts_query = select(GitHubAccount).where(GitHubAccount.provider == "github")
    if account_uuid:
        accounts_query = accounts_query.where(GitHubAccount.id == account_uuid)

    accounts = db.scalars(accounts_query).all()
    if not accounts:
        return

    for account in accounts:
        api_url = _resolve_account_api_url(db=db, account=account)
        token = account.access_token_encrypted
        if not token:
            continue

        try:
            client = GitHubClient(base_url=api_url, personal_access_token=token)
            repositories_data = await client.list_repositories()
        except GitHubIntegrationError as exc:
            if account_uuid:
                raise GitHubIntegrationError(
                    "Unable to fetch repositories from GitHub for this account. Please reconnect GitHub account or verify token scopes.",
                ) from exc
            continue

        existing_repositories = db.scalars(
            select(Repository).where(
                Repository.owner_id == account.user_id,
                Repository.provider == "github",
            )
        ).all()
        existing_by_external_id = {repository.external_id: repository for repository in existing_repositories}

        for repo_data in repositories_data:
            _upsert_discovered_repository(
                db=db,
                account=account,
                repo_data=repo_data,
                existing_by_external_id=existing_by_external_id,
            )

    db.commit()


def _resolve_account_api_url(db: Session, account: GitHubAccount) -> str:
    option = db.scalar(
        select(GitHubImportOption)
        .where(GitHubImportOption.github_account_id == account.id)
        .order_by(GitHubImportOption.updated_at.desc())
    )
    if option and option.github_api_url:
        return option.github_api_url

    return settings.github_api_url


def _upsert_discovered_repository(
    *,
    db: Session,
    account: GitHubAccount,
    repo_data: dict,
    existing_by_external_id: dict[str, Repository],
) -> None:
    external_id = str(repo_data["id"])
    default_branch = repo_data.get("default_branch") or "main"

    repository = existing_by_external_id.get(external_id)
    if repository is None:
        repository = Repository(
            owner_id=account.user_id,
            provider="github",
            external_id=external_id,
            full_name=repo_data["full_name"],
            description=repo_data.get("description"),
            owner_username=repo_data.get("owner", {}).get("login"),
            owner_avatar_url=repo_data.get("owner", {}).get("avatar_url"),
            html_url=repo_data.get("html_url"),
            is_private=bool(repo_data.get("private", False)),
            default_branch=default_branch,
            is_active=False,
        )
        db.add(repository)
        db.flush()
        existing_by_external_id[external_id] = repository
        return

    repository.full_name = repo_data["full_name"]
    repository.description = repo_data.get("description")
    repository.owner_username = repo_data.get("owner", {}).get("login")
    repository.owner_avatar_url = repo_data.get("owner", {}).get("avatar_url")
    repository.html_url = repo_data.get("html_url")
    repository.is_private = bool(repo_data.get("private", False))
    repository.default_branch = default_branch


@router.patch("/{repository_id}/status", response_model=RepositoryStatusUpdateResponse)
def update_repository_status(
    repository_id: str,
    payload: RepositoryStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> RepositoryStatusUpdateResponse:
    repository = db.scalar(select(Repository).where(Repository.id == repository_id))
    if repository is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    normalized_status = payload.status.strip().upper()
    if normalized_status not in {"ACTIVE", "INACTIVE"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid repository status")

    repository.is_active = normalized_status == "ACTIVE"
    db.commit()

    return RepositoryStatusUpdateResponse(id=str(repository.id), status=normalized_status)


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_repository(repository_id: str, db: Session = Depends(get_db)) -> None:
    repository = db.scalar(select(Repository).where(Repository.id == repository_id))
    if repository is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    db.delete(repository)
    db.commit()
