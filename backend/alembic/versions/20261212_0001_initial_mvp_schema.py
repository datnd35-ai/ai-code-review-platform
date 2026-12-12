"""initial mvp schema

Revision ID: 20261212_0001
Revises:
Create Date: 2026-12-12 10:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20261212_0001"
down_revision = None
branch_labels = None
depends_on = None


pull_request_state = postgresql.ENUM(
    "open",
    "closed",
    "merged",
    name="pull_request_state",
    create_type=False,
)
review_status = postgresql.ENUM(
    "pending",
    "running",
    "completed",
    "failed",
    name="review_status",
    create_type=False,
)
finding_severity = postgresql.ENUM(
    "critical",
    "high",
    "medium",
    "low",
    "info",
    name="finding_severity",
    create_type=False,
)
finding_category = postgresql.ENUM(
    "logic",
    "security",
    "performance",
    "code_quality",
    "best_practice",
    name="finding_category",
    create_type=False,
)
review_comment_type = postgresql.ENUM(
    "ai_suggestion",
    "reviewer_note",
    "system",
    name="review_comment_type",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    pull_request_state.create(bind, checkfirst=True)
    review_status.create(bind, checkfirst=True)
    finding_severity.create(bind, checkfirst=True)
    finding_category.create(bind, checkfirst=True)
    review_comment_type.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("avatar_url", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "github_accounts",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("provider_account_id", sa.String(length=120), nullable=False),
        sa.Column("username", sa.String(length=120), nullable=False),
        sa.Column("access_token_encrypted", sa.String(length=2048), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "provider_account_id", name="uq_github_accounts_provider_account"),
    )
    op.create_index(op.f("ix_github_accounts_user_id"), "github_accounts", ["user_id"], unique=False)

    op.create_table(
        "repositories",
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("default_branch", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("full_name"),
        sa.UniqueConstraint("provider", "external_id", name="uq_repositories_provider_external_id"),
    )
    op.create_index(op.f("ix_repositories_owner_id"), "repositories", ["owner_id"], unique=False)

    op.create_table(
        "pull_requests",
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("author_username", sa.String(length=120), nullable=False),
        sa.Column("state", pull_request_state, nullable=False),
        sa.Column("head_sha", sa.String(length=64), nullable=False),
        sa.Column("base_branch", sa.String(length=255), nullable=False),
        sa.Column("merged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repository_id", "number", name="uq_pull_requests_repository_number"),
    )
    op.create_index(op.f("ix_pull_requests_repository_id"), "pull_requests", ["repository_id"], unique=False)

    op.create_table(
        "code_reviews",
        sa.Column("pull_request_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", review_status, nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("total_findings", sa.Integer(), nullable=False),
        sa.Column("llm_model", sa.String(length=120), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["pull_request_id"], ["pull_requests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_code_reviews_pull_request_id"), "code_reviews", ["pull_request_id"], unique=False)
    op.create_index(op.f("ix_code_reviews_requested_by_user_id"), "code_reviews", ["requested_by_user_id"], unique=False)

    op.create_table(
        "review_findings",
        sa.Column("code_review_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_path", sa.String(length=1000), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("severity", finding_severity, nullable=False),
        sa.Column("category", finding_category, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("suggested_fix", sa.Text(), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["code_review_id"], ["code_reviews.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_review_findings_code_review_id"), "review_findings", ["code_review_id"], unique=False)

    op.create_table(
        "review_comments",
        sa.Column("code_review_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("finding_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("comment_type", review_comment_type, nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("author_name", sa.String(length=120), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["code_review_id"], ["code_reviews.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["finding_id"], ["review_findings.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_review_comments_code_review_id"), "review_comments", ["code_review_id"], unique=False)
    op.create_index(op.f("ix_review_comments_finding_id"), "review_comments", ["finding_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_review_comments_finding_id"), table_name="review_comments")
    op.drop_index(op.f("ix_review_comments_code_review_id"), table_name="review_comments")
    op.drop_table("review_comments")

    op.drop_index(op.f("ix_review_findings_code_review_id"), table_name="review_findings")
    op.drop_table("review_findings")

    op.drop_index(op.f("ix_code_reviews_requested_by_user_id"), table_name="code_reviews")
    op.drop_index(op.f("ix_code_reviews_pull_request_id"), table_name="code_reviews")
    op.drop_table("code_reviews")

    op.drop_index(op.f("ix_pull_requests_repository_id"), table_name="pull_requests")
    op.drop_table("pull_requests")

    op.drop_index(op.f("ix_repositories_owner_id"), table_name="repositories")
    op.drop_table("repositories")

    op.drop_index(op.f("ix_github_accounts_user_id"), table_name="github_accounts")
    op.drop_table("github_accounts")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    review_comment_type.drop(bind, checkfirst=True)
    finding_category.drop(bind, checkfirst=True)
    finding_severity.drop(bind, checkfirst=True)
    review_status.drop(bind, checkfirst=True)
    pull_request_state.drop(bind, checkfirst=True)
