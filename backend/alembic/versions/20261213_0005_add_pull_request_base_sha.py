"""add pull request base sha

Revision ID: 20261213_0005
Revises: 20261212_0004
Create Date: 2026-12-13 09:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "20261213_0005"
down_revision = "20261212_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "pull_requests",
        sa.Column("base_sha", sa.String(length=64), nullable=False, server_default="unknown"),
    )
    op.alter_column("pull_requests", "base_sha", server_default=None)


def downgrade() -> None:
    op.drop_column("pull_requests", "base_sha")
