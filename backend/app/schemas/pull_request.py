from pydantic import BaseModel


class PullRequestItemResponse(BaseModel):
    id: str
    repository_id: str
    number: int
    title: str
    repository: str
    author: str
    state: str
    base_sha: str
    head_sha: str
    latest_run_title: str
    latest_commit: str
    latest_review_id: str | None = None
    latest_review_status: str | None = None
    latest_duration_sec: int
    result_passed: int
    result_failed: int
    result_warnings: int
    result_skipped: int
    updated_at: str


class PullRequestListResponse(BaseModel):
    items: list[PullRequestItemResponse]


class PullRequestSyncResponse(BaseModel):
    repositories_synced: int
    pull_requests_synced: int
