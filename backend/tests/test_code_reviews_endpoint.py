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


def test_create_code_review_creates_pending_review() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        user = User(email="owner@example.com", display_name="Repo Owner", is_active=True)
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
        db.commit()

        repository_id = str(repository.id)
        owner_id = str(repository.owner_id)
        pull_request_id = str(pull_request.id)
        pull_request_number = pull_request.number
        base_sha = pull_request.base_sha
        head_sha = pull_request.head_sha

    def override_get_db():
        db: Session = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/code-reviews",
            json={
                "repository_id": repository_id,
                "pull_request_id": pull_request_id,
                "pull_request_number": pull_request_number,
                "base_sha": base_sha,
                "head_sha": head_sha,
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    payload = response.json()

    assert payload["repository_id"] == repository_id
    assert payload["pull_request_id"] == pull_request_id
    assert payload["pull_request_number"] == 42
    assert payload["status"] == "PENDING"

    with Session(engine) as db:
        reviews = db.query(CodeReview).all()
        assert len(reviews) == 1
        assert str(reviews[0].pull_request_id) == pull_request_id
        assert str(reviews[0].requested_by_user_id) == owner_id
        assert reviews[0].status == ReviewStatus.PENDING
