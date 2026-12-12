from pydantic import BaseModel, ConfigDict, Field, SecretStr


class GitHubConnectRequest(BaseModel):
    personal_access_token: SecretStr = Field(min_length=10)
    github_api_url: str | None = None
    user_email: str | None = Field(default=None, min_length=3, max_length=255)
    display_name: str | None = Field(default=None, max_length=120)


class GitHubRepositoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    external_id: str
    full_name: str
    default_branch: str
    is_private: bool
    html_url: str | None = None


class GitHubConnectResponse(BaseModel):
    account_username: str
    provider_account_id: str
    user_email: str
    repositories_synced: int
    repositories: list[GitHubRepositoryItem]
