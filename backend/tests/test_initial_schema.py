# ruff: noqa: I001

import app.models  # noqa: F401
from app.database.base import Base


REQUIRED_TABLES = {
    "users",
    "github_accounts",
    "github_import_options",
    "llm_provider_configs",
    "llm_pinned_models",
    "repositories",
    "pull_requests",
    "code_reviews",
    "review_findings",
    "review_comments",
}


def test_initial_schema_tables_registered() -> None:
    table_names = set(Base.metadata.tables.keys())
    assert REQUIRED_TABLES.issubset(table_names)
