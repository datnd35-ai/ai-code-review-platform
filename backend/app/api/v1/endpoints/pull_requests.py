from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.code_review import CodeReview, ReviewStatus
from app.models.github_account import GitHubAccount
from app.models.github_import_option import GitHubImportOption
from app.models.pull_request import PullRequest, PullRequestState
from app.models.repository import Repository
from app.schemas.pull_request import (
    PullRequestItemResponse,
    PullRequestListResponse,
    PullRequestSyncResponse,
)
from app.services.github_integration import GitHubClient, GitHubIntegrationError

router = APIRouter(prefix="/pull-requests", tags=["pull-requests"])


@router.post("/sync", response_model=PullRequestSyncResponse)
async def sync_pull_requests(db: Session = Depends(get_db)) -> PullRequestSyncResponse:
    repositories = db.scalars(
        select(Repository)
        .where(Repository.provider == "github")
        .order_by(Repository.is_active.desc(), Repository.updated_at.desc())
        .limit(50)
    ).all()

    if not repositories:
        return PullRequestSyncResponse(repositories_synced=0, pull_requests_synced=0)

    accounts_by_user_id = {
        account.user_id: account
        for account in db.scalars(select(GitHubAccount).where(GitHubAccount.provider == "github")).all()
    }

    repositories_synced = 0
    pull_requests_synced = 0

    for repository in repositories:
        account = accounts_by_user_id.get(repository.owner_id)
        token = account.access_token_encrypted if account else None
        if not token:
            continue

        api_url = _resolve_account_api_url(db=db, account=account)

        try:
            client = GitHubClient(base_url=api_url, personal_access_token=token)
            github_pull_requests = await client.list_pull_requests(repository.full_name)
        except GitHubIntegrationError:
            continue

        existing_pull_requests = db.scalars(
            select(PullRequest).where(PullRequest.repository_id == repository.id)
        ).all()
        existing_by_number = {
            pull_request.number: pull_request for pull_request in existing_pull_requests
        }

        for github_pull_request in github_pull_requests:
            if not isinstance(github_pull_request, dict):
                continue

            pull_request_number_raw = github_pull_request.get("number")
            try:
                pull_request_number = int(pull_request_number_raw)
            except (TypeError, ValueError):
                continue

            pull_request = existing_by_number.get(pull_request_number)

            if pull_request is None:
                pull_request = PullRequest(
                    repository_id=repository.id,
                    number=pull_request_number,
                    title=github_pull_request.get("title") or f"PR #{pull_request_number}",
                    author_username=github_pull_request.get("user", {}).get("login") or "unknown",
                    state=_resolve_pull_request_state(github_pull_request),
                    base_sha=github_pull_request.get("base", {}).get("sha") or "unknown",
                    head_sha=github_pull_request.get("head", {}).get("sha") or "unknown",
                    base_branch=github_pull_request.get("base", {}).get("ref") or repository.default_branch,
                    merged_at=_parse_github_datetime(github_pull_request.get("merged_at")),
                )
                db.add(pull_request)
                pull_requests_synced += 1
                continue

            pull_request.title = github_pull_request.get("title") or pull_request.title
            pull_request.author_username = (
                github_pull_request.get("user", {}).get("login")
                or pull_request.author_username
            )
            pull_request.state = _resolve_pull_request_state(github_pull_request)
            pull_request.base_sha = github_pull_request.get("base", {}).get("sha") or pull_request.base_sha
            pull_request.head_sha = github_pull_request.get("head", {}).get("sha") or pull_request.head_sha
            pull_request.base_branch = github_pull_request.get("base", {}).get("ref") or pull_request.base_branch
            pull_request.merged_at = _parse_github_datetime(github_pull_request.get("merged_at"))
            pull_requests_synced += 1

        repositories_synced += 1

    db.commit()
    return PullRequestSyncResponse(
        repositories_synced=repositories_synced,
        pull_requests_synced=pull_requests_synced,
    )


@router.get("", response_model=PullRequestListResponse)
def list_pull_requests(db: Session = Depends(get_db)) -> PullRequestListResponse:
    pull_requests = db.execute(
        select(PullRequest, Repository)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .order_by(PullRequest.updated_at.desc())
    ).all()

    pull_request_ids = [pull_request.id for pull_request, _ in pull_requests]
    latest_reviews_by_pull_request_id: dict[str, CodeReview] = {}

    if pull_request_ids:
        review_rows = db.execute(
            select(CodeReview)
            .where(CodeReview.pull_request_id.in_(pull_request_ids))
            .order_by(CodeReview.pull_request_id.asc(), CodeReview.created_at.desc())
        ).scalars()

        for review in review_rows:
            key = str(review.pull_request_id)
            if key not in latest_reviews_by_pull_request_id:
                latest_reviews_by_pull_request_id[key] = review

    items: list[PullRequestItemResponse] = []

    for pull_request, repository in pull_requests:
        latest_review = latest_reviews_by_pull_request_id.get(str(pull_request.id))

        result_passed = 0
        result_failed = 0
        result_warnings = 0
        result_skipped = 0
        latest_duration_sec = 0

        if latest_review is not None:
            if latest_review.status == ReviewStatus.COMPLETED:
                result_passed = 1
                result_warnings = max(0, latest_review.total_findings)
            elif latest_review.status == ReviewStatus.FAILED:
                result_failed = 1
            elif latest_review.status in {ReviewStatus.PENDING, ReviewStatus.RUNNING}:
                result_skipped = 1

            if latest_review.updated_at and latest_review.created_at:
                latest_duration_sec = max(
                    0,
                    int((latest_review.updated_at - latest_review.created_at).total_seconds()),
                )

        repository_name = repository.full_name.split("/")[-1]
        latest_commit = f"#{pull_request.head_sha[:7]}"
        updated_at_iso = pull_request.updated_at.astimezone(timezone.utc).isoformat()

        items.append(
            PullRequestItemResponse(
                id=str(pull_request.id),
                repository_id=str(repository.id),
                number=pull_request.number,
                title=pull_request.title,
                repository=repository_name,
                author=pull_request.author_username,
                state=pull_request.state.value.upper(),
                base_sha=pull_request.base_sha,
                head_sha=pull_request.head_sha,
                latest_run_title=f"{pull_request.title} #{pull_request.number}",
                latest_commit=latest_commit,
                latest_review_id=str(latest_review.id) if latest_review else None,
                latest_review_status=latest_review.status.value.upper() if latest_review else None,
                latest_duration_sec=latest_duration_sec,
                result_passed=result_passed,
                result_failed=result_failed,
                result_warnings=result_warnings,
                result_skipped=result_skipped,
                updated_at=updated_at_iso,
            )
        )

    return PullRequestListResponse(items=items)


def _resolve_account_api_url(db: Session, account: GitHubAccount) -> str:
    option = db.scalar(
        select(GitHubImportOption)
        .where(GitHubImportOption.github_account_id == account.id)
        .order_by(GitHubImportOption.updated_at.desc())
    )
    if option and option.github_api_url:
        return option.github_api_url

    return settings.github_api_url


def _resolve_pull_request_state(github_pull_request: dict) -> PullRequestState:
    if github_pull_request.get("merged_at"):
        return PullRequestState.MERGED

    state = str(github_pull_request.get("state", "open")).lower()
    if state == "closed":
        return PullRequestState.CLOSED

    return PullRequestState.OPEN


def _parse_github_datetime(raw_value: str | None) -> datetime | None:
    if not raw_value:
        return None

    normalized = raw_value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None
