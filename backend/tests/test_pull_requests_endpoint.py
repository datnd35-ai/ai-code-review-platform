from datetime import datetime, timedelta, timezone

import app.models  # noqa: F401
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.code_review import CodeReview, ReviewStatus
from app.models.pull_request import PullRequest, PullRequestState
from app.models.repository import Repository
from app.models.user import User


def test_list_pull_requests_returns_real_db_data() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        user = User(
            email="owner@example.com",
            display_name="Repo Owner",
            is_active=True,
        )
        db.add(user)
        db.flush()

        repository = Repository(
            owner_id=user.id,
            provider="github",
            external_id="repo-1",
            full_name="acme/backend",
            description="Backend repository",
            owner_username="acme",
            is_private=False,
            default_branch="main",
            is_active=True,
        )
        db.add(repository)
        db.flush()

        pull_request = PullRequest(
            repository_id=repository.id,
            number=42,
            title="Improve timeout handling",
            author_username="alice",
            state=PullRequestState.OPEN,
            base_sha="1234567890abcdef",
            head_sha="abcdef1234567890",
            base_branch="main",
        )
        db.add(pull_request)
        db.flush()

        created_at = datetime.now(tz=timezone.utc) - timedelta(seconds=90)
        updated_at = created_at + timedelta(seconds=25)

        latest_review = CodeReview(
            pull_request_id=pull_request.id,
            requested_by_user_id=user.id,
            status=ReviewStatus.COMPLETED,
            total_findings=3,
        )
        latest_review.created_at = created_at
        latest_review.updated_at = updated_at
        db.add(latest_review)
        db.commit()
        repository_id = str(repository.id)

    def override_get_db():
        db: Session = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)
        response = client.get("/api/v1/pull-requests")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert "items" in payload
    assert len(payload["items"]) == 1

    item = payload["items"][0]
    assert item["number"] == 42
    assert item["title"] == "Improve timeout handling"
    assert item["repository"] == "backend"
    assert item["repository_id"] == repository_id
    assert item["author"] == "alice"
    assert item["state"] == "OPEN"
    assert item["base_sha"] == "1234567890abcdef"
    assert item["head_sha"] == "abcdef1234567890"
    assert item["latest_commit"] == "#abcdef1"
    assert item["latest_review_status"] == "COMPLETED"
    assert item["latest_duration_sec"] == 25
    assert item["result_passed"] == 1
    assert item["result_failed"] == 0
    assert item["result_warnings"] == 3
    assert item["result_skipped"] == 0
