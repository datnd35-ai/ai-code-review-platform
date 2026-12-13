"""add models setup tables

Revision ID: 20261212_0004
Revises: 20261212_0003
Create Date: 2026-12-12 18:10:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20261212_0004"
down_revision = "20261212_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "llm_provider_configs",
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("provider_group", sa.String(length=50), nullable=False),
        sa.Column("api_key", sa.String(length=500), nullable=True),
        sa.Column("base_url", sa.String(length=500), nullable=True),
        sa.Column("model", sa.String(length=120), nullable=True),
        sa.Column("small_model", sa.String(length=120), nullable=True),
        sa.Column("is_disabled", sa.Boolean(), nullable=False),
        sa.Column("is_current", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider"),
    )
    op.create_index(op.f("ix_llm_provider_configs_provider"), "llm_provider_configs", ["provider"], unique=False)

    op.create_table(
        "llm_pinned_models",
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "model", name="uq_llm_pinned_models_provider_model"),
    )
    op.create_index(op.f("ix_llm_pinned_models_provider"), "llm_pinned_models", ["provider"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_llm_pinned_models_provider"), table_name="llm_pinned_models")
    op.drop_table("llm_pinned_models")
    op.drop_index(op.f("ix_llm_provider_configs_provider"), table_name="llm_provider_configs")
    op.drop_table("llm_provider_configs")
