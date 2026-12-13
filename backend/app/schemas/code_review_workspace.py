import uuid

from pydantic import BaseModel


class CodeReviewFindingItemResponse(BaseModel):
    id: str
    pull_request_id: str
    repository: str
    repository_full_name: str
    pull_request_number: int
    pull_request_title: str
    file_path: str
    line: int
    title: str
    severity: str
    status: str
    updated_at: str


class CodeReviewFindingsResponse(BaseModel):
    items: list[CodeReviewFindingItemResponse]


class CodeReviewCommentItemResponse(BaseModel):
    id: str
    author: str
    body: str
    file_path: str
    line: int | None
    created_at: str


class PullRequestFileChangeResponse(BaseModel):
    file_path: str
    patch: str
    comments: list[CodeReviewCommentItemResponse]


class PullRequestChangeDetailResponse(BaseModel):
    pull_request_id: str
    repository: str
    repository_full_name: str
    pull_request_number: int
    pull_request_title: str
    files: list[PullRequestFileChangeResponse]


class CodeReviewCreateRequest(BaseModel):
    repository_id: uuid.UUID
    pull_request_id: uuid.UUID
    pull_request_number: int
    base_sha: str
    head_sha: str


class CodeReviewCreateResponse(BaseModel):
    review_id: str
    repository_id: str
    pull_request_id: str
    pull_request_number: int
    status: str
    base_sha: str
    head_sha: str
