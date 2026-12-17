from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import app


def test_models_provider_setup_and_catalog() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db: Session = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        baseline = client.get("/api/v1/models/data")
        assert baseline.status_code == 200
        baseline_payload = baseline.json()
        assert baseline_payload["settings"]["provider"] is None
        assert len(baseline_payload["providers"]) >= 5

        save_response = client.post(
            "/api/v1/models/providers",
            json={
                "provider": "openai",
                "key": "sk-test-openai-12345",
                "model": "gpt-4.1",
                "small_model": "gpt-4o-mini",
                "activate": True,
            },
        )
        assert save_response.status_code == 200
        save_payload = save_response.json()
        assert save_payload["ok"] is True
        assert save_payload["settings"]["provider"] == "openai"
        assert save_payload["settings"]["model"] == "gpt-4.1"

        disable_current = client.post(
            "/api/v1/models/providers",
            json={
                "provider": "openai",
                "disabled": True,
            },
        )
        assert disable_current.status_code == 200
        disable_payload = disable_current.json()
        assert disable_payload["settings"]["provider"] is None
        openai_after_disable = next(
            item
            for item in disable_payload["providers"]
            if item["provider"] == "openai"
        )
        assert openai_after_disable["disabled"] is True
        assert openai_after_disable["current"] is False
        assert openai_after_disable["status"] == "disabled"

        catalog_response = client.get("/api/v1/models/catalog", params={"provider": "openai"})
        assert catalog_response.status_code == 200
        catalog_payload = catalog_response.json()
        assert len(catalog_payload) >= 1
        assert catalog_payload[0]["id"]
    finally:
        app.dependency_overrides.clear()


def test_models_pin_actions() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db: Session = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        pin_response = client.post(
            "/api/v1/models/pin",
            json={
                "provider": "openai",
                "model": "gpt-4o-mini",
                "action": "pin",
            },
        )
        assert pin_response.status_code == 200
        assert "openai:gpt-4o-mini" in pin_response.json()["settings"]["pinned_models"]

        default_response = client.post(
            "/api/v1/models/pin",
            json={
                "provider": "openai",
                "model": "gpt-4o-mini",
                "action": "default",
            },
        )
        assert default_response.status_code == 200
        assert default_response.json()["settings"]["default_pinned_model"] == "openai:gpt-4o-mini"

        unpin_response = client.post(
            "/api/v1/models/pin",
            json={
                "provider": "openai",
                "model": "gpt-4o-mini",
                "action": "unpin",
            },
        )
        assert unpin_response.status_code == 200
        assert "openai:gpt-4o-mini" not in unpin_response.json()["settings"]["pinned_models"]
    finally:
        app.dependency_overrides.clear()
