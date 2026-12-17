from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.code_review import CodeReview, ReviewStatus
from app.models.github_account import GitHubAccount
from app.models.github_import_option import GitHubImportOption
from app.models.pull_request import PullRequest, PullRequestState
from app.models.repository import Repository
from app.schemas.code_review_workspace import (
    CodeReviewCommentItemResponse,
    CodeReviewCreateRequest,
    CodeReviewCreateResponse,
    CodeReviewFindingItemResponse,
    CodeReviewFindingsResponse,
    PullRequestChangeDetailResponse,
    PullRequestFileChangeResponse,
)
from app.services.github_integration import GitHubClient, GitHubIntegrationError

router = APIRouter(prefix="/code-reviews", tags=["code-reviews"])


@router.post("", response_model=CodeReviewCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_code_review(
    payload: CodeReviewCreateRequest,
    db: Session = Depends(get_db),
) -> CodeReviewCreateResponse:
    row = db.execute(
        select(PullRequest, Repository)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .where(PullRequest.id == payload.pull_request_id)
    ).first()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pull request not found")

    pull_request, repository = row

    if repository.id != payload.repository_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Repository does not match pull request")

    if pull_request.number != payload.pull_request_number:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pull request number does not match")

    if pull_request.base_sha != payload.base_sha or pull_request.head_sha != payload.head_sha:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Pull request SHA is outdated. Please sync and retry")

    review = CodeReview(
        pull_request_id=pull_request.id,
        requested_by_user_id=repository.owner_id,
        status=ReviewStatus.PENDING,
        summary=f"AI review requested for PR #{pull_request.number}",
        total_findings=0,
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    return CodeReviewCreateResponse(
        review_id=str(review.id),
        repository_id=str(repository.id),
        pull_request_id=str(pull_request.id),
        pull_request_number=pull_request.number,
        status=review.status.value.upper(),
        base_sha=pull_request.base_sha,
        head_sha=pull_request.head_sha,
    )


@router.get("/findings", response_model=CodeReviewFindingsResponse)
async def list_code_review_findings(db: Session = Depends(get_db)) -> CodeReviewFindingsResponse:
    rows = db.execute(
        select(PullRequest, Repository)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .order_by(PullRequest.updated_at.desc())
        .limit(40)
    ).all()

    if not rows:
        return CodeReviewFindingsResponse(items=[])

    accounts_by_user_id = {
        account.user_id: account
        for account in db.scalars(select(GitHubAccount).where(GitHubAccount.provider == "github")).all()
    }

    items: list[CodeReviewFindingItemResponse] = []

    for pull_request, repository in rows:
        account = accounts_by_user_id.get(repository.owner_id)
        if account is None or not account.access_token_encrypted:
            continue

        api_url = _resolve_account_api_url(db=db, account=account)

        try:
            client = GitHubClient(base_url=api_url, personal_access_token=account.access_token_encrypted)
            files = await client.list_pull_request_files(repository.full_name, pull_request.number)
            comments = await client.list_pull_request_review_comments(repository.full_name, pull_request.number)
        except (GitHubIntegrationError, httpx.HTTPError):
            continue

        comments_by_path: dict[str, list[dict]] = {}
        for comment in comments:
            path = str(comment.get("path") or "")
            if not path:
                continue
            comments_by_path.setdefault(path, []).append(comment)

        if not files:
            items.append(
                CodeReviewFindingItemResponse(
                    id=f"{pull_request.id}:no-file",
                    pull_request_id=str(pull_request.id),
                    repository=repository.full_name.split("/")[-1],
                    repository_full_name=repository.full_name,
                    pull_request_number=pull_request.number,
                    pull_request_title=pull_request.title,
                    file_path="(no changed file)",
                    line=1,
                    title=f"Review PR #{pull_request.number}: {pull_request.title}",
                    severity="SUGGESTION",
                    status="RESOLVED" if pull_request.state == PullRequestState.MERGED else "OPEN",
                    updated_at=_to_utc_iso(pull_request.updated_at),
                )
            )
            continue

        for file_item in files[:3]:
            file_path = str(file_item.get("filename") or "")
            if not file_path:
                continue

            first_comment = comments_by_path.get(file_path, [None])[0]
            line_value = 1
            if first_comment is not None:
                line_value = int(first_comment.get("line") or first_comment.get("original_line") or 1)

            items.append(
                CodeReviewFindingItemResponse(
                    id=f"{pull_request.id}:{file_path}",
                    pull_request_id=str(pull_request.id),
                    repository=repository.full_name.split("/")[-1],
                    repository_full_name=repository.full_name,
                    pull_request_number=pull_request.number,
                    pull_request_title=pull_request.title,
                    file_path=file_path,
                    line=line_value,
                    title=f"Review changed file {file_path} in PR #{pull_request.number}",
                    severity="WARNING" if first_comment is not None else "SUGGESTION",
                    status="RESOLVED" if pull_request.state == PullRequestState.MERGED else "OPEN",
                    updated_at=_to_utc_iso(pull_request.updated_at),
                )
            )

    items.sort(key=lambda finding: finding.updated_at, reverse=True)
    return CodeReviewFindingsResponse(items=items)


@router.get("/pull-requests/{pull_request_id}/changes", response_model=PullRequestChangeDetailResponse)
async def get_pull_request_changes(
    pull_request_id: str,
    file_path: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PullRequestChangeDetailResponse:
    row = db.execute(
        select(PullRequest, Repository)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .where(PullRequest.id == pull_request_id)
    ).first()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pull request not found")

    pull_request, repository = row
    account = db.scalar(
        select(GitHubAccount).where(
            GitHubAccount.user_id == repository.owner_id,
            GitHubAccount.provider == "github",
        )
    )

    if account is None or not account.access_token_encrypted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing GitHub account token")

    api_url = _resolve_account_api_url(db=db, account=account)

    try:
        client = GitHubClient(base_url=api_url, personal_access_token=account.access_token_encrypted)
        files = await client.list_pull_request_files(repository.full_name, pull_request.number)
        comments = await client.list_pull_request_review_comments(repository.full_name, pull_request.number)
    except GitHubIntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    comments_by_path: dict[str, list[dict]] = {}
    for comment in comments:
        path = str(comment.get("path") or "")
        if not path:
            continue
        comments_by_path.setdefault(path, []).append(comment)

    normalized_filter = file_path.strip() if file_path else None
    file_items: list[PullRequestFileChangeResponse] = []

    for file_item in files:
        current_path = str(file_item.get("filename") or "")
        if not current_path:
            continue
        if normalized_filter and current_path != normalized_filter:
            continue

        raw_comments = comments_by_path.get(current_path, [])
        mapped_comments = [
            CodeReviewCommentItemResponse(
                id=str(comment.get("id") or ""),
                author=str(comment.get("user", {}).get("login") or "unknown"),
                body=str(comment.get("body") or ""),
                file_path=current_path,
                line=(
                    int(comment.get("line"))
                    if comment.get("line") is not None
                    else (
                        int(comment.get("original_line"))
                        if comment.get("original_line") is not None
                        else None
                    )
                ),
                created_at=str(comment.get("created_at") or ""),
            )
            for comment in raw_comments
        ]

        file_items.append(
            PullRequestFileChangeResponse(
                file_path=current_path,
                patch=str(file_item.get("patch") or ""),
                comments=mapped_comments,
            )
        )

    return PullRequestChangeDetailResponse(
        pull_request_id=str(pull_request.id),
        repository=repository.full_name.split("/")[-1],
        repository_full_name=repository.full_name,
        pull_request_number=pull_request.number,
        pull_request_title=pull_request.title,
        files=file_items,
    )


def _resolve_account_api_url(db: Session, account: GitHubAccount) -> str:
    option = db.scalar(
        select(GitHubImportOption)
        .where(GitHubImportOption.github_account_id == account.id)
        .order_by(GitHubImportOption.updated_at.desc())
    )
    if option and option.github_api_url:
        return option.github_api_url

    return settings.github_api_url


def _to_utc_iso(value: datetime) -> str:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC).isoformat()
    return value.astimezone(UTC).isoformat()
