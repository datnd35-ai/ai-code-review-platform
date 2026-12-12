import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.github_account import GitHubAccount


class GitHubImportOption(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "github_import_options"
    __table_args__ = (
        UniqueConstraint(
            "github_account_id",
            "integration_name",
            name="uq_github_import_options_account_integration",
        ),
    )

    github_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("github_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="github")
    integration_name: Mapped[str] = mapped_column(String(120), nullable=False)
    github_api_url: Mapped[str] = mapped_column(String(500), nullable=False)
    organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    parent_project: Mapped[str | None] = mapped_column(String(255), nullable=True)
    import_all_repositories: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    repositories: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    public_roles: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    import_issues: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    closed_issue_state: Mapped[str | None] = mapped_column(String(120), nullable=True)
    assignees_issue_field: Mapped[str | None] = mapped_column(String(120), nullable=True)
    issue_label_mappings: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)

    github_account: Mapped["GitHubAccount"] = relationship(
        "GitHubAccount",
        back_populates="import_options",
    )
