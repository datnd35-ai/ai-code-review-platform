from pydantic import BaseModel


class RepositoryItemResponse(BaseModel):
    id: str
    name: str
    full_name: str
    description: str
    owner: str
    avatar_url: str
    visibility: str
    default_branch: str
    pull_request_count: int
    review_count: int
    last_review_at: str | None
    connected_at: str
    status: str


class RepositoryListStatsResponse(BaseModel):
    total_repositories: int
    active_repositories: int
    total_pull_requests: int
    total_reviews: int


class RepositoryListResponse(BaseModel):
    stats: RepositoryListStatsResponse
    items: list[RepositoryItemResponse]


class RepositoryStatusUpdateRequest(BaseModel):
    status: str


class RepositoryStatusUpdateResponse(BaseModel):
    id: str
    status: str


class GithubAccountItemResponse(BaseModel):
    id: str
    username: str
    display_name: str


class ConnectableRepositoryItemResponse(BaseModel):
    id: str
    name: str
    full_name: str
    description: str
    owner: str
    avatar_url: str
    visibility: str
    default_branch: str
    account_id: str


class RepositoryBulkConnectRequest(BaseModel):
    repository_ids: list[str]


class RepositoryBulkConnectResponse(BaseModel):
    connected_count: int
