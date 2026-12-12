"""add github import options table

Revision ID: 20261212_0002
Revises: 20261212_0001
Create Date: 2026-12-12 15:20:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "20261212_0002"
down_revision = "20261212_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "github_import_options",
        sa.Column("github_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("integration_name", sa.String(length=120), nullable=False),
        sa.Column("github_api_url", sa.String(length=500), nullable=False),
        sa.Column("organization", sa.String(length=255), nullable=True),
        sa.Column("parent_project", sa.String(length=255), nullable=True),
        sa.Column("import_all_repositories", sa.Boolean(), nullable=False),
        sa.Column("repositories", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("public_roles", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("import_issues", sa.Boolean(), nullable=False),
        sa.Column("closed_issue_state", sa.String(length=120), nullable=True),
        sa.Column("assignees_issue_field", sa.String(length=120), nullable=True),
        sa.Column("issue_label_mappings", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["github_account_id"], ["github_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "github_account_id",
            "integration_name",
            name="uq_github_import_options_account_integration",
        ),
    )
    op.create_index(op.f("ix_github_import_options_github_account_id"), "github_import_options", ["github_account_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_github_import_options_github_account_id"), table_name="github_import_options")
    op.drop_table("github_import_options")
