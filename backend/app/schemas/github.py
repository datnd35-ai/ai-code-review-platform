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


class GitHubIssueLabelMapping(BaseModel):
    gitHubIssueLabel: str = Field(min_length=1, max_length=255)
    oneDevIssueField: str = Field(min_length=1, max_length=255)


class GitHubIssueImportOption(BaseModel):
    publicRoles: list[str] = Field(default_factory=list)
    importIssues: bool = True
    closedIssueState: str | None = Field(default=None, max_length=120)
    assigneesIssueField: str | None = Field(default=None, max_length=120)
    issueLabelMappings: list[GitHubIssueLabelMapping] = Field(default_factory=list)


class GitHubImportOptionsRequest(BaseModel):
    personal_access_token: SecretStr = Field(min_length=10)
    provider: str = Field(default="github", max_length=50)
    integrationName: str = Field(default="GitHub", min_length=1, max_length=120)
    github_api_url: str | None = None
    organization: str | None = Field(default=None, max_length=255)
    parentProject: str | None = Field(default=None, max_length=255)
    importAllRepositories: bool = False
    repositories: list[str] = Field(default_factory=list)
    issueImportOption: GitHubIssueImportOption


class GitHubImportOptionsResponse(BaseModel):
    account_username: str
    provider_account_id: str
    integration_name: str
    organization: str | None
    parent_project: str | None
    import_all_repositories: bool
    repositories_count: int
    import_issues: bool
    issue_label_mappings_count: int
