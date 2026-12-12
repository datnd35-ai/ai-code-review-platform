"""add repository metadata fields

Revision ID: 20261212_0003
Revises: 20261212_0002
Create Date: 2026-12-12 16:20:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "20261212_0003"
down_revision = "20261212_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("repositories", sa.Column("description", sa.String(length=1000), nullable=True))
    op.add_column("repositories", sa.Column("owner_username", sa.String(length=120), nullable=True))
    op.add_column("repositories", sa.Column("owner_avatar_url", sa.String(length=500), nullable=True))
    op.add_column("repositories", sa.Column("html_url", sa.String(length=500), nullable=True))
    op.add_column(
        "repositories",
        sa.Column("is_private", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.alter_column("repositories", "is_private", server_default=None)


def downgrade() -> None:
    op.drop_column("repositories", "is_private")
    op.drop_column("repositories", "html_url")
    op.drop_column("repositories", "owner_avatar_url")
    op.drop_column("repositories", "owner_username")
    op.drop_column("repositories", "description")
