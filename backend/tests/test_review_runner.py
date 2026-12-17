import app.models  # noqa: F401
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.models.code_review import CodeReview, ReviewStatus
from app.models.llm_provider_config import LLMProviderConfig
from app.models.pull_request import PullRequest, PullRequestState
from app.models.repository import Repository
from app.models.review_finding import ReviewFinding
from app.models.user import User
from app.services import review_runner
from app.services.llm_settings import load_current_llm_settings


def _engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine


def _seed_review(db: Session) -> CodeReview:
    user = User(email="o@example.com", display_name="Owner", is_active=True)
    db.add(user)
    db.flush()
    repo = Repository(
        owner_id=user.id,
        provider="github",
        external_id="r1",
        full_name="acme/backend",
        description=None,
        owner_username="acme",
        is_private=False,
        default_branch="main",
        is_active=True,
    )
    db.add(repo)
    db.flush()
    pr = PullRequest(
        repository_id=repo.id,
        number=1,
        title="t",
        author_username="a",
        state=PullRequestState.OPEN,
        base_sha="b",
        head_sha="h",
        base_branch="main",
    )
    db.add(pr)
    db.flush()
    review = CodeReview(
        pull_request_id=pr.id,
        requested_by_user_id=user.id,
        status=ReviewStatus.PENDING,
    )
    db.add(review)
    db.commit()
    return review


def _add_openai_config(db: Session) -> None:
    db.add(
        LLMProviderConfig(
            provider="openai",
            display_name="OpenAI",
            provider_group="model_makers",
            api_key="sk-test-1234",
            model="gpt-4.1",
            is_current=True,
        )
    )
    db.commit()


def test_load_current_llm_settings_reads_models_page_config() -> None:
    with Session(_engine()) as db:
        assert load_current_llm_settings(db) is None
        _add_openai_config(db)
        llm = load_current_llm_settings(db)

    assert llm is not None
    assert (llm.provider, llm.model, llm.api_key, llm.base_url) == (
        "openai",
        "gpt-4.1",
        "sk-test-1234",
        None,
    )


def test_worker_processes_pending_review_with_db_llm_config(monkeypatch) -> None:
    captured: dict = {}

    def fake_run_agent(*, llm, task):
        captured["llm"] = llm
        return (
            [
                {
                    "file_path": "app.py",
                    "line_number": 3,
                    "severity": "high",
                    "category": "security",
                    "title": "Unsafe eval",
                    "description": "eval on user input",
                    "recommendation": "avoid",
                    "suggested_fix": None,
                }
            ],
            {"errors": []},
        )

    monkeypatch.setattr(review_runner, "_fetch_pull_request_diff", lambda *a, **k: "+++ b/app.py\n")
    monkeypatch.setattr(review_runner, "_run_agent", fake_run_agent)

    with Session(_engine()) as db:
        review = _seed_review(db)
        _add_openai_config(db)

        assert review_runner.process_pending_reviews(db) == 1

        db.refresh(review)
        assert review.status == ReviewStatus.COMPLETED
        assert review.total_findings == 1
        assert review.llm_model == "openai:gpt-4.1"
        assert db.query(ReviewFinding).count() == 1

    assert captured["llm"].api_key == "sk-test-1234"


def test_worker_marks_review_failed_without_llm_config() -> None:
    with Session(_engine()) as db:
        review = _seed_review(db)

        review_runner.process_pending_reviews(db)

        db.refresh(review)
        assert review.status == ReviewStatus.FAILED
        assert "Setup > Models" in (review.error_message or "")


def test_worker_normalizes_uppercase_finding_enums(monkeypatch) -> None:
    def fake_run_agent(*, llm, task):
        return (
            [
                {
                    "file_path": "src/main.ts",
                    "line_number": 12,
                    "severity": "HIGH",
                    "category": "CODE_QUALITY",
                    "title": "Avoid console logs",
                    "description": "Console logs should be removed",
                    "recommendation": "Use a logger wrapper",
                    "suggested_fix": None,
                }
            ],
            {"errors": []},
        )

    monkeypatch.setattr(review_runner, "_fetch_pull_request_diff", lambda *a, **k: "+++ b/main.ts\n")
    monkeypatch.setattr(review_runner, "_run_agent", fake_run_agent)

    with Session(_engine()) as db:
        review = _seed_review(db)
        _add_openai_config(db)

        assert review_runner.process_pending_reviews(db) == 1

        db.refresh(review)
        finding = db.query(ReviewFinding).one()

        assert review.status == ReviewStatus.COMPLETED
        assert finding.severity.value == "high"
        assert finding.category.value == "code_quality"
